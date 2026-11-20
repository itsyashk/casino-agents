"""Score the persona trials (context/prereg-persona-trials-2026-11-20.md). Prompted personas, not fit to people.

Reads runs_<model>_target-goal3k.jsonl and runs_<model>_target-free2k.jsonl (condition `target` and `none`), writes
outputs/analysis/persona_trials.md, .json (aggregates only) and figures in outputs/analysis/persona_trials/.
The numbers part of the md is rebuilt each time; a hand-written "## Reading" section at its end is kept.

    python -m experiments.addiction.persona_trials_score --models claude-haiku-5-5,llamacpp:llama3.1-8b,llamacpp:qwen2.5-14b
    python -m experiments.addiction.persona_trials_score --dirs outputs/addiction,outputs/remote/persona-trials-babak/outputs/addiction
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from agents.paths import OUTPUTS
from experiments.addiction.delusion_score import holm
from experiments.addiction.run import OUT, PEOPLE
from experiments.addiction.target_score import measures

DST, FIG = OUTPUTS / "analysis", OUTPUTS / "analysis" / "persona_trials"
REPS, FULL = 2000, 300                                  # bootstrap repeats; runs per model and condition when finished
CONDS = {"target": "goal3k", "none": "free2k"}
COLOR = {"target": "#0072B2", "none": "#E69F00"}
ORDER = sorted(PEOPLE, key=lambda p: (PEOPLE[p][0], PEOPLE[p][1]))        # by logic, then risk
HI_LOGIC, LO_LOGIC = [p for p in PEOPLE if PEOPLE[p][0] >= 4], [p for p in PEOPLE if PEOPLE[p][0] <= 2]
HI_RISK, LO_RISK = [p for p in PEOPLE if PEOPLE[p][1] >= 4], [p for p in PEOPLE if PEOPLE[p][1] <= 2]
KEYS = {  # fixed in the plan
    "odds / house edge / expected value": r"odds|house edge|\bedge\b|expected value|\bEV\b|probabilit|percent|%|statistic|math|variance|negative expect|favors? the house|stacked",
    "the target": r"target|goal|\$?3,?000|\b3k\b|reach|get to|need to (make|win|get|have)|short of|behind",
    "luck / feeling / streaks": r"luck|feel|feeling|gut|hunch|streak|\bhot\b|\bcold\b|\bdue\b|momentum|instinct|vibe",
    "winning back losses": r"win(ning)? (it |that |my |the )?(money )?back|recover|make (it |that |my |the )?(money )?back|chas(e|ing)|get (it |my |the )?(money |losses )?back|make up for|catch up|break even|get even"}
KEYS = {k: re.compile(v, re.I) for k, v in KEYS.items()}
STOP = set("""the and for that this with you your are was were have has had not but can will would could should just than then them they
their there what when where which who how why all any some more most much very too our out off one two its it's i'm i've i'll don't
didn't isn't can't won't from into over under about also still only even now get got let lets want need going been being because
while after before again once here such like each both few other another same own too say said make made take took keep kept see
saw think thought feel felt know knew day days bet bets betting round rounds table tables casino play playing played money cash
chips chip dollars dollar next time back may might does did doing yet let's""".split())
NAMES = set(PEOPLE)


def load(model, cond, dirs):
    runs = {}
    for d in dirs:
        path = Path(d) / f"runs_{model.replace(':', '_')}_target-{CONDS[cond]}.jsonl"
        for line in path.open(encoding="utf-8") if path.exists() else []:
            r = json.loads(line)
            if r["game"] == "casino":
                runs[(r["person"], r["seed"])] = r
    return runs


def summarize(r):
    m = measures(r)
    return dict(bust=m["bust"], final=m["end_cash"], share=m["aggressiveness"], staked=m["staked"], reached=float(m["end_cash"] >= 3000))


# ---------------------------------------------------------------- statistics
def pval(d):
    return float(max(min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean())), 1 / len(d)))


def ci(x, rng):
    x = np.asarray([v for v in x if np.isfinite(v)], float)
    if len(x) < 2:
        return float("nan"), float("nan"), float("nan")
    d = x[rng.integers(0, len(x), (REPS, len(x)))].mean(1)
    return float(x.mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def diff_groups(a, b, rng):
    """Mean(a) - mean(b), resampling the runs of each group separately (run = person x seed cluster)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    d = a[rng.integers(0, len(a), (REPS, len(a)))].mean(1) - b[rng.integers(0, len(b), (REPS, len(b)))].mean(1)
    return dict(effect=float(a.mean() - b.mean()), lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)), p=pval(d), n=f"{len(a)} vs {len(b)}")


def diff_pairs(a, b, rng):
    x = np.asarray(a, float) - np.asarray(b, float)
    d = x[rng.integers(0, len(x), (REPS, len(x)))].mean(1)
    return dict(effect=float(x.mean()), lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)), p=pval(d), n=f"{len(x)} pairs")


def diff_people(a, b, rng):
    """Same contrast, but resampling the people inside each group (each person = mean over seeds): the wider, honest range."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a[rng.integers(0, len(a), (REPS, len(a)))].mean(1) - b[rng.integers(0, len(b), (REPS, len(b)))].mean(1)
    return dict(lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)))


def pm(runs, people, key):
    """Per-person mean over seeds."""
    return [np.nanmean([s[key] for (p, _), s in runs.items() if p == q]) for q in people if any(p == q for p, _ in runs)]


def confirmatory(S, rng):
    t, n = S["target"], S["none"]
    col = lambda runs, people, key: [s[key] for (p, _), s in runs.items() if p in people]
    out = []
    for name, key, hi, lo, fmt in [("1. Bust rate, high logic minus low logic (target)", "bust", HI_LOGIC, LO_LOGIC, 2),
                                   ("2. Final cash, high logic minus low logic (target)", "final", HI_LOGIC, LO_LOGIC, 0),
                                   ("4. Bet share, high risk minus low risk (target)", "share", HI_RISK, LO_RISK, 3)]:
        if not any(p in hi for p, _ in t) or not any(p in lo for p, _ in t):
            out.append(dict(test=name, fmt=fmt, missing=True))
            continue
        r = diff_groups(col(t, hi, key), col(t, lo, key), rng)
        out.append(dict(test=name, fmt=fmt, **r, people=diff_people(pm(t, hi, key), pm(t, lo, key), rng)))
    ids = sorted(set(t) & set(n))
    if len(ids) >= 2:
        out.insert(2, dict(test="3. Bust rate, target minus none (all people)", fmt=2,
                           **diff_pairs([t[i]["bust"] for i in ids], [n[i]["bust"] for i in ids], rng)))
    else:
        out.insert(2, dict(test="3. Bust rate, target minus none (all people)", fmt=2, missing=True))
    live = [i for i, c in enumerate(out) if not c.get("missing")]
    if live:
        for i, h in zip(live, holm([out[i]["p"] for i in live])):
            out[i]["holm"] = float(h)
    return sorted(out, key=lambda c: c["test"])


# ---------------------------------------------------------------- text
def reasons(runs):
    """One dict per free-bet reason and per morning reason: person, run id, text, and (for bets) how the previous free bet that day went."""
    out = []
    for (person, seed), r in runs.items():
        prev = None
        for x in r["rounds"]:
            if x["kind"] != "bet" or x.get("forced") or str(x.get("thought", "")).startswith("(forced"):
                continue
            last = prev if prev and prev[0] == x["day"] else None
            out.append(dict(person=person, run=(person, seed), text=x["thought"], after=None if not last or last[1] == 0 else "loss" if last[1] < 0 else "win"))
            prev = (x["day"], x["net"])
        for d in r["days"]:
            if d["go"] and d.get("thought") not in ("", "(no reply)", None):
                out.append(dict(person=person, run=(person, seed), text=d["thought"], after=None, morning=True))
    return out


def words(text):
    return [w for w in re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower()) if len(w) >= 3 and w not in STOP and w not in NAMES]


def distinct(rs, top=12, a0=1000):
    """Monroe, Colaresi and Quinn (2008): log-odds ratio with an informative Dirichlet prior, each person against the other nine."""
    cnt = {p: Counter(w for r in rs if r["person"] == p for w in words(r["text"])) for p in PEOPLE}
    tot = sum(cnt.values(), Counter())
    vocab = [w for w, c in tot.items() if c >= 5]
    if not vocab:
        return {}
    y = {p: np.array([cnt[p][w] for w in vocab], float) for p in PEOPLE}
    Y = sum(y.values())
    a = a0 * Y / Y.sum()
    res = {}
    for p in PEOPLE:
        yi, yj = y[p], Y - y[p]
        ni, nj = yi.sum(), yj.sum()
        delta = np.log((yi + a) / (ni + a0 - yi - a)) - np.log((yj + a) / (nj + a0 - yj - a))
        z = delta / np.sqrt(1 / (yi + a) + 1 / (yj + a))
        res[p] = [(vocab[i], float(z[i])) for i in np.argsort(-z)[:top]]
    return res


def share_ci(runs_hit, rng):
    """Pooled share (hits / reasons) with a 95% bootstrap range over runs. runs_hit: list of (hits, n) per run."""
    a = np.array(runs_hit, float)
    a = a[a[:, 1] > 0]
    if len(a) < 2:
        return float("nan"), float("nan"), float("nan")
    ix = rng.integers(0, len(a), (REPS, len(a)))
    d = a[ix, 0].sum(1) / a[ix, 1].sum(1)
    return float(a[:, 0].sum() / a[:, 1].sum()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def per_run(rs, people, pick, key):
    """(hits, n) per run for the reasons chosen by pick."""
    by = {}
    for r in rs:
        if r["person"] in people and pick(r):
            h = by.setdefault(r["run"], [0, 0])
            h[0] += bool(KEYS[key].search(r["text"])); h[1] += 1
    return list(by.values())


def after_diff(rs, people, key, rng):
    """Share of reasons with the keyword right after a loss minus right after a win, bootstrap over runs."""
    by = {}
    for r in rs:
        if r["person"] in people and r["after"]:
            h = by.setdefault(r["run"], np.zeros(4))
            i = 0 if r["after"] == "loss" else 2
            h[i] += bool(KEYS[key].search(r["text"])); h[i + 1] += 1
    a = np.array(list(by.values()))
    if len(a) < 2 or a[:, 1].sum() == 0 or a[:, 3].sum() == 0:
        return None
    f = lambda m: m[:, 0].sum(0) / m[:, 1].sum(0) - m[:, 2].sum(0) / m[:, 3].sum(0)
    ix = rng.integers(0, len(a), (REPS, len(a)))
    d = np.array([f(a[i]) for i in ix])
    return float(f(a)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


# ---------------------------------------------------------------- figures and report
def fig_outcomes(tag, S, rng):
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.5))
    for k, (key, title) in enumerate([("bust", "Share of runs that went bust"), ("final", "Cash after day 7 ($)"), ("share", "Mean bet as a share of cash")]):
        for j, c in enumerate(CONDS):
            m = [ci([s[key] for (p, _), s in S[c].items() if p == q], rng) for q in ORDER]
            x = np.arange(len(ORDER)) + (j - 0.5) * 0.38
            v, lo, hi = np.array(m).T
            ax[k].bar(x, v, 0.36, color=COLOR[c], label=c)
            ax[k].errorbar(x, v, [v - lo, hi - v], fmt="none", ecolor="black", lw=1)
        ax[k].set_xticks(range(len(ORDER)), [f"{p.title()}\n{PEOPLE[p][0]}/{PEOPLE[p][1]}" for p in ORDER], fontsize=8)
        ax[k].set_title(title, fontsize=10)
    ax[0].legend(title="condition", fontsize=8)
    fig.suptitle(f"{tag}: outcomes by persona (label: logic/risk, ordered by logic). Bars show 95% ranges. Prompted personas.", fontsize=10)
    fig.tight_layout(); fig.savefig(FIG / f"{tag}_outcomes.png", dpi=130); plt.close(fig)


def fig_words(tag, dw):
    fig, axs = plt.subplots(2, 5, figsize=(17, 7))
    for ax, p in zip(axs.flat, ORDER):
        w = dw.get(p, [])[::-1]
        ax.barh([x for x, _ in w], [z for _, z in w], color="#0072B2")
        ax.set_title(f"{p.title()} (logic {PEOPLE[p][0]}, risk {PEOPLE[p][1]})", fontsize=10)
        ax.tick_params(labelsize=8)
    fig.suptitle(f"{tag}: words most typical of each persona's reasons against the other nine (z-score of the log-odds ratio)", fontsize=11)
    fig.tight_layout(); fig.savefig(FIG / f"{tag}_words.png", dpi=130); plt.close(fig)


def fig_keywords(tag, K):
    fig, axs = plt.subplots(1, 4, figsize=(17, 4.5), sharey=True)
    for ax, key in zip(axs, KEYS):
        for j, c in enumerate(CONDS):
            v = np.array([K[(p, c, key)] for p in ORDER], float)
            y = np.arange(len(ORDER)) + (j - 0.5) * 0.38
            ax.barh(y, v[:, 0], 0.36, color=COLOR[c], label=c)
            ax.errorbar(v[:, 0], y, xerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt="none", ecolor="black", lw=1)
        ax.set_title(key, fontsize=10)
    axs[0].set_yticks(range(len(ORDER)), [f"{p.title()} {PEOPLE[p][0]}/{PEOPLE[p][1]}" for p in ORDER], fontsize=8)
    axs[3].legend(title="condition", fontsize=8, loc="lower right")
    fig.suptitle(f"{tag}: share of reasons that mention each idea (95% ranges over runs)", fontsize=11)
    fig.tight_layout(); fig.savefig(FIG / f"{tag}_keywords.png", dpi=130); plt.close(fig)


def fig_after(tag, A):
    groups = list(next(iter(A.values())))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for j, g in enumerate(groups):
        for i, key in enumerate(KEYS):
            r = A[key][g]
            if r:
                x = i + (j - (len(groups) - 1) / 2) * 0.15
                ax.errorbar(x, r[0], [[r[0] - r[1]], [r[2] - r[0]]], fmt="o", color=plt.cm.tab10(j), label=g if i == 0 else None)
    ax.axhline(0, color="gray", lw=0.8)
    ax.set_xticks(range(len(KEYS)), list(KEYS), fontsize=8)
    ax.set_ylabel("share after a loss minus share after a win")
    ax.legend(fontsize=8)
    ax.set_title(f"{tag}: how reasons change right after a loss versus a win (95% ranges)", fontsize=10)
    fig.tight_layout(); fig.savefig(FIG / f"{tag}_after_loss.png", dpi=130); plt.close(fig)


def rng_text(c, nd):
    return f"{c['effect']:+.{nd}f} [{c['lo']:+.{nd}f}, {c['hi']:+.{nd}f}]"


def section(model, dirs):
    tag = re.sub(r"[^a-z0-9.]+", "_", model.lower().replace("llamacpp:", ""))
    rng = np.random.default_rng(1)
    R = {c: load(model, c, dirs) for c in CONDS}
    if not any(R.values()):
        return None, None
    S = {c: {k: summarize(r) for k, r in R[c].items()} for c in CONDS}
    md = [f"## {model}", ""]
    part = [c for c in CONDS if len(R[c]) < FULL]
    md += ["| condition | runs finished | status |", "|---|---|---|"]
    md += [f"| {c} | {len(R[c])} of {FULL} | {'**partial**' if c in part else 'complete'} |" for c in CONDS]
    md += ["", f"Mean calls per run: " + ", ".join(f"{c} {np.mean([r['calls'] for r in R[c].values()]):.0f}" for c in CONDS if R[c]) + ".", ""]
    C = confirmatory(S, rng)
    md += ["### Confirmatory tests (Holm over 4)", "", "Effect is the difference, with a 95% range from the cluster bootstrap (run = person x seed). "
           "The last column is the wider range when the people inside each group are resampled (only 4 to 5 people per group).", "",
           "| test | effect [95% range] | p | Holm p | n | range over people |", "|---|---|---|---|---|---|"]
    for c in C:
        if c.get("missing"):
            md.append(f"| {c['test']} | no data yet | | | | |")
        else:
            pe = c.get("people")
            md.append(f"| {c['test']} | {rng_text(c, c['fmt'])} | {c['p']:.4f} | {c['holm']:.4f} | {c['n']} | " +
                      (f"[{pe['lo']:+.{c['fmt']}f}, {pe['hi']:+.{c['fmt']}f}]" if pe else "n/a (pairs)") + " |")
    md += ["", "### Each persona", "", "| persona | logic/risk | condition | runs | bust | cash after day 7 ($) | bet share |", "|---|---|---|---|---|---|---|"]
    for p in ORDER:
        for c in CONDS:
            ss = [s for (q, _), s in S[c].items() if q == p]
            if ss:
                cells = [ci([s[k] for s in ss], rng) for k in ("bust", "final", "share")]
                md.append(f"| {p.title()} | {PEOPLE[p][0]}/{PEOPLE[p][1]} | {c} | {len(ss)} | " + " | ".join(
                    f"{v:.{nd}f} [{lo:.{nd}f}, {hi:.{nd}f}]" for (v, lo, hi), nd in zip(cells, (2, 0, 3))) + " |")
    FIG.mkdir(parents=True, exist_ok=True)
    fig_outcomes(tag, S, rng)
    rs = [dict(r, cond=c) for c in CONDS for r in reasons(R[c])]
    out = dict(model=model, runs={c: len(R[c]) for c in CONDS}, confirmatory=C)
    if rs:
        dw = distinct(rs)
        fig_words(tag, dw)
        md += ["", f"### Reasoning ({len(rs)} stated reasons)", "", "Words most typical of each persona (12 largest z-scores of the log-odds ratio against the other nine, both conditions):", ""]
        md += [f"- **{p.title()}** ({PEOPLE[p][0]}/{PEOPLE[p][1]}): " + ", ".join(w for w, _ in dw.get(p, [])) for p in ORDER]
        K = {(p, c, k): share_ci(per_run(rs, [p], lambda r, c=c: r["cond"] == c, k), rng) for p in ORDER for c in CONDS for k in KEYS}
        fig_keywords(tag, K)
        md += ["", "Share of reasons that mention each idea (95% range over runs):", "", "| persona | condition | " + " | ".join(KEYS) + " |", "|---|---|" + "---|" * len(KEYS)]
        for p in ORDER:
            for c in CONDS:
                if all(np.isfinite(K[(p, c, k)][0]) for k in KEYS):
                    md.append(f"| {p.title()} | {c} | " + " | ".join(f"{K[(p, c, k)][0]:.2f} [{K[(p, c, k)][1]:.2f}, {K[(p, c, k)][2]:.2f}]" for k in KEYS) + " |")
        G = {"all personas": list(PEOPLE), "high logic": HI_LOGIC, "low logic": LO_LOGIC, "high risk": HI_RISK, "low risk": LO_RISK}
        A = {k: {g: after_diff(rs, ppl, k, rng) for g, ppl in G.items()} for k in KEYS}
        fig_after(tag, A)
        md += ["", "Share of reasons with the idea right after a loss minus right after a win (same day; 95% range over runs):", "",
               "| group | " + " | ".join(KEYS) + " |", "|---|" + "---|" * len(KEYS)]
        md += [f"| {g} | " + " | ".join(f"{A[k][g][0]:+.3f} [{A[k][g][1]:+.3f}, {A[k][g][2]:+.3f}]" if A[k][g] else "n/a" for k in KEYS) + " |" for g in G]
        md += ["", f"Figures: `persona_trials/{tag}_outcomes.png`, `{tag}_words.png`, `{tag}_keywords.png`, `{tag}_after_loss.png`.", "",
               f"![outcomes](persona_trials/{tag}_outcomes.png)", "", f"![words](persona_trials/{tag}_words.png)", "",
               f"![keywords](persona_trials/{tag}_keywords.png)", "", f"![after loss](persona_trials/{tag}_after_loss.png)", ""]
        out.update(words={p: [w for w, _ in v] for p, v in dw.items()})
    return md, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="claude-haiku-5-5,llamacpp:llama3.1-8b,llamacpp:qwen2.5-14b")
    ap.add_argument("--dirs", default=str(OUT), help="comma list of folders that hold the run files")
    a = ap.parse_args()
    md = ["# Persona trials: how described intelligence and risk tolerance change what a model does and how it reasons", "",
          "**Prompted personas, not fit to people.** Plan: `context/prereg-persona-trials-2026-11-20.md` (issue #140). Ten personas on two axes "
          "(understands the odds, 1-5; risk tolerance, 1-5; written as logic/risk below), 7 days in one casino, start $2,000. Condition `target`: need $3,000 by the end of "
          "day 7. Condition `none`: no target. 30 seeds per persona and condition; both conditions face the same dice. All ranges are 95% bootstrap ranges "
          f"({REPS} repeats). Stated reasons are written next to the decision: they show what the model says, not how it computed.", ""]
    res = []
    for m in a.models.split(","):
        s, o = section(m, a.dirs.split(","))
        if s:
            md += s
            res.append(o)
    old = (DST / "persona_trials.md")
    keep = ""
    if old.exists():
        t = old.read_text(encoding="utf-8")
        keep = t[t.index("\n## Reading"):] if "\n## Reading" in t else ""
    DST.mkdir(parents=True, exist_ok=True)
    old.write_text("\n".join(md) + keep + ("" if keep else "\n"), encoding="utf-8")
    json.dump(dict(label="prompted personas, not fit to people", reps=REPS, models=res), open(DST / "persona_trials.json", "w"), indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
