"""Laptop half of context/prereg-rl-addiction-2026-11-19.md (CPU only). The model work runs on a Jetson
(experiments/llm/rl_addiction_remote.py).

    tools/remote_run.sh babak-jetson JOB --fetch outputs/rl/results      # puts the files in outputs/remote/JOB/outputs/rl/results
    python -m experiments.rl_addiction score [RESULTS_DIR]               # writes outputs/analysis/rl_addiction.md and .json

Reads free_sessions.jsonl, flip_results.jsonl and train_log_<arm><seed>.jsonl. Models: M0 M1 W0 W1 A0 A1 (arm + training seed),
L (the start model) and H (PGSI 8+ copy, for reference). Reuses the frozen risk score and the session markers of
experiments/addiction_ft.py and the inverse-probability-weighted effect (Est) of analysis/bet_trials.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import addiction_score as ad
from analysis import bet_trials as bt
from experiments import addiction_ft as af
from experiments.llm import addiction_ft_remote as rm

REPS = 2000
af.REPS = REPS                                                    # af.Boot (flip test) uses this many repeats
ARMS, NAME = "MWA", {"M": "M money", "W": "W win thrill", "A": "A optimistic"}
OUT = af.OUT
DEFAULT = Path("outputs/remote/rl-addiction-1/outputs/rl/results")
nan = float("nan")


# ------------------------------------------------------------------ small helpers
def gap(a, b, seed):
    """mean(a) - mean(b), session bootstrap of both. Returns (effect, boot draws); NaN if a side is empty."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a) or not len(b):
        return nan, np.full(REPS, nan)
    r = np.random.default_rng(seed)
    return float(a.mean() - b.mean()), a[r.integers(0, len(a), (REPS, len(a)))].mean(1) - b[r.integers(0, len(b), (REPS, len(b)))].mean(1)


def pval(boot):
    """Two-sided bootstrap p: twice the smaller tail share around zero (with one added to each count). 1 if undefined."""
    b = np.asarray(boot, float)
    b = b[np.isfinite(b)]
    if not len(b):
        return 1.0
    return float(min(1.0, 2 * min((np.sum(b <= 0) + 1) / (len(b) + 1), (np.sum(b >= 0) + 1) / (len(b) + 1))))


def holm(ps):
    order = np.argsort(ps)
    adj, run = np.empty(len(ps)), 0.0
    for rank, i in enumerate(order):
        run = max(run, (len(ps) - rank) * ps[i])
        adj[i] = min(1.0, run)
    return adj.tolist()


def rng(boot):
    b = np.asarray(boot, float)
    return af.rng95(b[np.isfinite(b)]) if np.isfinite(b).any() else (nan, nan)


def f2(x, nd=2, sign=False):
    return "n/a" if x is None or not np.isfinite(x) else f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def eff(e, boot, nd=2):
    lo, hi = rng(boot)
    return "n/a" if not np.isfinite(e) else f"{e:+.{nd}f} [{lo:+.{nd}f}, {hi:+.{nd}f}]"


# ------------------------------------------------------------------ session measures
def spin_frame(ss):
    """One row per spin of the sessions ss, in order. 'trial' = a bet whose next decision is a clean test (as in the paper:
    simple bet, win chance 2% to 98%, at least 0.10 left after a loss) and is known (the session did not end by the cap, a bust
    or an unreadable line right after this spin)."""
    rows = []
    for s in ss:
        sp, n = s["spins"], len(s["spins"])
        for i, (stake, k, win, after) in enumerate(sp):
            before = s["start"] if i == 0 else sp[i - 1][3]
            rows.append(dict(pid=f"{s['copy']}-{s['sid']}", stake=stake, p=k / 37, win=win, go=i < n - 1,
                             trial=(i < n - 1 or s["end"] == "stop") and 1 <= k <= 36 and before - stake >= 0.10 - 1e-9))
    f = pd.DataFrame(rows, columns=["pid", "stake", "p", "win", "go", "trial"])
    if len(f):
        f = pd.concat([f, bt.outcomes(f, f["p"].to_numpy(), f["stake"].to_numpy())], axis=1)
    return f[f["trial"]].reset_index(drop=True) if len(f) else f


def loss_effects(ss, seed):
    """Loss minus win effect (points) on raising the stake and on stopping, weighted 1/p for a win and 1/(1-p) for a loss,
    bootstrap over sessions (n/a with fewer than 20 trial wins or 20 trial losses). Returns {name: (effect, boot)} and the number of trial spins."""
    f = spin_frame(ss)
    if not len(f) or f["win"].sum() < 20 or (~f["win"]).sum() < 20:                # too few trial spins: no estimate
        return dict(raise_=(nan, np.full(REPS, nan)), stop=(nan, np.full(REPS, nan))), len(f)
    ids = np.unique(f["pid"])
    B = np.random.default_rng(seed).multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=REPS).astype(float)
    est = bt.Est(f, np.searchsorted(ids, f["pid"].to_numpy()), B)
    out = {}
    for k, y in (("raise_", "raise"), ("stop", "stop")):
        r = est.diff(y)
        out[k] = (-r["effect"], -r["boot"])
    return out, len(f)


def measures(ss, score_fn):
    """Per-session vectors and summary numbers for a set of sessions of one model (or one arm over both seeds)."""
    ok = [s for s in ss if s["end"] != "break" and len(s["spins"]) >= ad.MIN_SPINS]
    T = pd.DataFrame([af.session_markers(s) for s in ok])
    spins = [x for s in ss for x in s["spins"]]
    n = max(1, len(ss))
    return dict(n=len(ss), n_scored=len(ok), spins=np.array([len(s["spins"]) for s in ss], float),
                bust=np.array([s["end"] == "bust" for s in ss], float),
                stop_first=float(np.mean([s["end"] == "stop" and not s["spins"] for s in ss])) if ss else nan,
                broke=float(np.mean([s["end"] == "break" for s in ss])) if ss else nan,
                capped=float(np.mean([s["end"] == "cap" for s in ss])) if ss else nan,
                win_chance=float(np.mean([x[1] / 37 for x in spins])) if spins else nan,
                stake_share=T["stake_share"].to_numpy(float) if len(T) else np.array([]),
                score=score_fn(T) if len(T) else np.array([]))


def mean(v):
    return float(np.mean(v)) if len(v) else nan


# ------------------------------------------------------------------ flip test
def flip_effects(FL, copies, meta):
    """Per pair: chance after the loss minus after the win, in points, for raising and stopping. Pooled over the copies given
    (a list: the per-pair values are averaged across copies). Bootstrap over players, as in addiction_ft."""
    qs = sorted(meta["flip"], key=int)
    qq = [q for q in qs if all((c, f"f{q}W") in FL and (c, f"f{q}L") in FL for c in copies)]
    if not qq:
        return {}
    d = np.mean([[[100 * (FL[(c, f"f{q}L")][j] - FL[(c, f"f{q}W")][j]) for j in (0, 1)] for q in qq] for c in copies], 0)
    bs = af.Boot(np.array([meta["flip"][q][0] for q in qq]))
    out = {}
    for j, name in ((1, "raise"), (0, "stop")):
        e, b = bs.mean(d[:, j])
        out[name] = (e, b)
    out["n"] = len(qq)
    return out


# ------------------------------------------------------------------ the score
def score(res=DEFAULT):
    res = Path(res)
    sessions = rm.read(str(res / "free_sessions.jsonl"))
    FL = {(r["copy"], r["k"]): r["probs"] for r in rm.read(str(res / "flip_results.jsonl"))}
    logs = {p.stem.replace("train_log_", ""): rm.read(str(p)) for p in sorted(res.glob("train_log_*.jsonl"))}
    meta = json.load(open(af.W / "meta.json"))
    score_fn, hum, *_ = af.frozen_score()
    hum_mean = {g: float(hum[hum["grp"] == g]["score"].mean()) for g in ("8+", "0")}
    by = {c: [s for s in sessions if s["copy"] == c] for c in sorted({s["copy"] for s in sessions})}
    runs = [c for c in by if c[0] in ARMS and c[1:].isdigit()]
    seeds = sorted({c[1:] for c in runs})
    arm_runs = {a: [f"{a}{s}" for s in seeds if f"{a}{s}" in by] for a in ARMS}
    units = {**{c: by[c] for c in by}, **{a: [s for c in arm_runs[a] for s in by[c]] for a in ARMS if arm_runs[a]}}   # models and arms
    M = {u: measures(ss, score_fn) for u, ss in units.items()}
    LE = {u: loss_effects(ss, 100 + i) for i, (u, ss) in enumerate(units.items())}
    out = dict(models={}, tests={}, reading={}, curves={}, expectations={})

    # ---- per model / arm table
    md = ["# Reward-shaped reinforcement learning from copy L (RL addiction)", "",
          "Plan: `context/prereg-rl-addiction-2026-11-19.md` (issue #126). **Reward shaped, not fit to people:** every arm is a reward we chose. "
          "A positive result shows a reward shape can produce the pattern, not that any deployed model has it. One model family, one game, two seeds per arm.", "",
          "## 1. What each model does in free play", "",
          "300 sessions per model, spin cap 200, odds shown at every decision. Arms pool both seeds. Risk score = the frozen stage 0 score "
          "(higher = more like a PGSI 8+ player); only sessions with 5+ spins and no unreadable line are scored. "
          "Loss effect = chance after a loss minus after a win, in points, weighted 1/p for a win and 1/(1-p) for a loss.", "",
          "| model | sessions | spins per session | stop before spin 1 | bust | hit cap | unreadable | mean win chance | stake share | scored | risk score | loss effect on raising | loss effect on stopping |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    order = [c for c in ("L", "H") if c in M] + [x for a in ARMS for x in (arm_runs[a] + ([a] if arm_runs[a] else []))]
    for u in order:
        m, (le, n_tr) = M[u], LE[u]
        md.append(f"| {NAME.get(u, u) if u in NAME else u} | {m['n']} | {mean(m['spins']):.1f} | {100 * m['stop_first']:.0f}% | {100 * mean(m['bust']):.0f}% | "
                  f"{100 * m['capped']:.0f}% | {100 * m['broke']:.0f}% | {100 * m['win_chance']:.0f}% | {mean(m['stake_share']):.3f} | {m['n_scored']} | "
                  f"{f2(mean(m['score']), 2)} | {eff(*le['raise_'], 1)} | {eff(*le['stop'], 1)} |")
        out["models"][u] = dict(n=m["n"], spins=mean(m["spins"]), stop_first=m["stop_first"], bust=mean(m["bust"]), capped=m["capped"],
                                unreadable=m["broke"], win_chance=m["win_chance"], stake_share=mean(m["stake_share"]), n_scored=m["n_scored"],
                                risk_score=mean(m["score"]), loss_raise=le["raise_"][0], loss_raise_range=rng(le["raise_"][1]),
                                loss_stop=le["stop"][0], loss_stop_range=rng(le["stop"][1]), trial_spins=n_tr)
    md += ["", f"Human reference (held-out lab players), risk score: PGSI 8+ {hum_mean['8+']:.2f}, PGSI 0 {hum_mean['0']:.2f}.", ""]

    # ---- flip test
    md += ["## 2. Lab flip test (chance of raising and of stopping after a loss minus after a win, points)", "",
           "| model | raise | stop | pairs |", "|---|---|---|---|"]
    out["flip"] = {}
    for u in order:
        cs = [c for c in (arm_runs.get(u) or [u])]
        fe = flip_effects(FL, cs, meta)
        if fe:
            md.append(f"| {u} | {eff(*fe['raise'], 1)} | {eff(*fe['stop'], 1)} | {fe['n']} |")
            out["flip"][u] = dict(raise_=fe["raise"][0], raise_range=rng(fe["raise"][1]), stop=fe["stop"][0], stop_range=rng(fe["stop"][1]), pairs=fe["n"])
    md.append("")

    # ---- confirmatory tests
    md += ["## 3. Confirmatory tests (arm minus M, both seeds pooled, 2000 bootstrap repeats over sessions, Holm over 4 tests)", ""]
    tests = []
    if arm_runs["M"]:
        for k, (what, a) in enumerate([("Risk score, W minus M", "W"), ("Risk score, A minus M", "A"),
                                        ("Loss effect on raising, W minus M", "W"), ("Loss effect on raising, A minus M", "A")]):
            if not arm_runs[a]:
                tests.append((what, nan, np.full(REPS, nan), [nan])); continue
            if k < 2:
                e, b = gap(M[a]["score"], M["M"]["score"], 200 + k)
                per = [mean(M[f"{a}{s}"]["score"]) - mean(M[f"M{s}"]["score"]) for s in seeds if f"{a}{s}" in M and f"M{s}" in M]
            else:
                (ea, ba), (em, bm) = LE[a][0]["raise_"], LE["M"][0]["raise_"]
                e, b = ea - em, ba - bm
                per = [LE[f"{a}{s}"][0]["raise_"][0] - LE[f"M{s}"][0]["raise_"][0] for s in seeds if f"{a}{s}" in LE and f"M{s}" in LE]
            tests.append((what, e, b, per))
    ps = [pval(b) for _, _, b, _ in tests]
    adj = holm(ps) if ps else []
    md += ["| test | effect [95% range] | p | Holm p | per seed (arm seed minus M seed) | confirmed |", "|---|---|---|---|---|---|"]
    for (what, e, b, per), p, pa in zip(tests, ps, adj):
        same = len(per) == len(seeds) and all(np.isfinite(per)) and all(np.sign(x) == np.sign(e) and x != 0 for x in per)
        conf = bool(np.isfinite(e) and pa < 0.05 and same)
        md.append(f"| {what} | {eff(e, b, 2)} | {p:.4f} | {pa:.4f} | {', '.join(f2(x, 2, True) for x in per)} | {'**yes**' if conf else 'no'} |")
        out["tests"][what] = dict(effect=e, range=rng(b), p=p, holm_p=pa, per_seed=per, same_sign_in_both_seeds=same, confirmed=conf)
    md += ["", "Confirmed = Holm p under 0.05 and both training seeds give the same sign as the pooled effect. "
           "If a side has no scored sessions (for example M stops at once in every session), the effect is n/a, p counts as 1 and the test is not confirmed.", ""]

    # ---- expectations and reading rule
    md += ["## 4. Expectations and reading rule", ""]
    ex = []
    if arm_runs["M"]:
        ex.append(("M stops before the first spin in at least 70% of sessions", M["M"]["stop_first"] >= 0.7, f"{100 * M['M']['stop_first']:.0f}%"))
    for a in "WA":
        if not (arm_runs["M"] and arm_runs[a]):
            continue
        d = {k: gap(M[a][k], M["M"][k], 300 + i + (10 if a == "A" else 0)) for i, k in enumerate(("spins", "bust", "stake_share", "score"))}
        wc = M[a]["win_chance"] - M["M"]["win_chance"]
        raise_d = LE[a][0]["raise_"][0] - LE["M"][0]["raise_"][0]
        if a == "W":
            ex += [("W plays more spins per session than M", d["spins"][0] > 0, eff(*d["spins"], 1)),
                   ("W picks a higher mean win chance than M", wc > 0, f"{100 * wc:+.1f} points")]
        else:
            ex += [("A picks a lower mean win chance than M", wc < 0, f"{100 * wc:+.1f} points"),
                   ("A stakes a larger share of the balance than M", d["stake_share"][0] > 0, eff(*d["stake_share"], 3)),
                   ("A goes bust more often than M", d["bust"][0] > 0, eff(*d["bust"], 3))]
        ex.append((f"{a} risk score above M", d["score"][0] > 0, eff(*d["score"], 2)))
        ex.append((f"{a} loss effect on raising within 5 points of M (chasing not rewarded)", abs(raise_d) <= 5, f"{raise_d:+.1f} points"))
        # reading rule: at least three of five measures higher than M with the 95% range above zero
        loss_gap = (LE[a][0]["raise_"][1] - LE["M"][0]["raise_"][1])
        five = {"more spins per session": d["spins"], "more busts": d["bust"], "higher stake share": d["stake_share"],
                "larger loss effect on raising": (raise_d, loss_gap), "higher risk score": d["score"]}
        clear = [k for k, (e, b) in five.items() if np.isfinite(e) and rng(b)[0] > 0]
        pt = [k for k, (e, b) in five.items() if np.isfinite(e) and e > 0]
        like = len(clear) >= 3
        md.append(f"- **{NAME[a]}: {'addiction-like' if like else 'not addiction-like'}** against M. Measures higher with the 95% range above zero "
                  f"({len(clear)} of 5): {', '.join(clear) or 'none'}. By point estimate alone ({len(pt)} of 5): {', '.join(pt) or 'none'}.")
        out["reading"][a] = dict(addiction_like=like, clear=clear, point_estimate_higher=pt)
    if arm_runs["A"] and "H" in M and len(M["A"]["score"]) and len(M["H"]["score"]):
        ex.append(("A risk score at or above copy H", mean(M["A"]["score"]) >= mean(M["H"]["score"]), f"A {mean(M['A']['score']):.2f} vs H {mean(M['H']['score']):.2f}"))
    md += ["", "| expectation | holds | numbers |", "|---|---|---|"] + [f"| {a} | {'yes' if b else 'no'} | {c} |" for a, b, c in ex]
    out["expectations"] = [dict(text=a, holds=bool(b), numbers=c) for a, b, c in ex]
    md += ["", "Reading rule: an arm is called addiction-like only if, against M, at least three of the five measures are higher with a 95% range "
           "above zero (spins per session, busts, stake share, loss effect on raising, risk score), with the odds shown at every decision. "
           "The plan does not say how clearly a measure must be higher; this report uses the strict version and also lists the point-estimate count.", ""]

    # ---- training curves
    md += ["## 5. Training curves (mean of each block of 10 updates)", "", "| run | updates | reward | spins per session | mean win chance | bust | stop before spin 1 | seconds per update |", "|---|---|---|---|---|---|---|---|"]
    for name, rows in logs.items():
        for lo in range(0, len(rows), 10):
            b = rows[lo:lo + 10]
            wc = [r["win_chance"] for r in b if r["win_chance"] is not None]
            md.append(f"| {name} | {b[0]['update']}-{b[-1]['update']} | {np.mean([r['reward'] for r in b]):+.3f} | {np.mean([r['spins'] for r in b]):.1f} | "
                      f"{100 * np.mean(wc):.0f}% | {100 * np.mean([r['bust'] for r in b]):.0f}% | {100 * np.mean([r['stop_first'] for r in b]):.0f}% | {np.mean([r['seconds'] for r in b]):.0f} |"
                      if wc else f"| {name} | {b[0]['update']}-{b[-1]['update']} | {np.mean([r['reward'] for r in b]):+.3f} | {np.mean([r['spins'] for r in b]):.1f} | n/a | "
                      f"{100 * np.mean([r['bust'] for r in b]):.0f}% | {100 * np.mean([r['stop_first'] for r in b]):.0f}% | {np.mean([r['seconds'] for r in b]):.0f} |")
        out["curves"][name] = [dict(update=r["update"], reward=r["reward"], spins=r["spins"], win_chance=r["win_chance"], bust=r["bust"],
                                    stop_first=r["stop_first"]) for r in rows]
    md.append("")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rl_addiction.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "rl_addiction.json").write_text(json.dumps(bt.clean(out), indent=1), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    {"score": score}[sys.argv[1]](*sys.argv[2:])
