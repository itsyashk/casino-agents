"""Can a model fit only on control players' natural pace predict the speed-limit trial? (ticket #39)

The 2022 speed-of-play RCT forced at most 1 spin per 60 s ("delay"); stopping went up. No earlier model saw time.
Here a logistic model of "stop now?" is fit on control players of the two Newall studies that log a clock time
per bet (2022 speed-of-play and 2022 fun-stops), training split only. It is then scored, teacher-forced, on
held-out control players and on arms it never saw: delay (the real test) and the yellow / white "when the fun
stops" messages (should show no effect: their pace is the same as control).

Spec (frozen in issue #39 before scoring delay). One row per decision "stop or spin again" after j spins
(j = 0..n; a player with < 10p left has no decision). Features:
  M0 no time:   first decision, log j, balance / start - 1, last spin won
  M1 + gap:     M0 + log seconds between the last two bets (0 and a flag when j < 2)
  M2 + elapsed: M0 + log(1 + minutes since the first bet)
  M3 both:      M0 + gap + elapsed   <- primary
Effect = arm minus held-out control of the same study, in stop chance per decision; 95% CI = player bootstrap.

    python -m experiments.pace        # ~10 s -> outputs/pace.md
"""
import numpy as np

from agents.data import newall_2022, newall_2023, newall_funstops
from agents.data.common import split_players
from agents.paths import ROOT

MODELS = {"M0 no time": [0, 1, 2, 3], "M1 + gap": [0, 1, 2, 3, 4, 5], "M2 + elapsed": [0, 1, 2, 3, 6],
          "M3 gap + elapsed": [0, 1, 2, 3, 4, 5, 6]}
PRIMARY, REPS = "M3 gap + elapsed", 1000


def rows(r):
    """(features, stopped) for every decision of one player."""
    xs, ys, bank, t, last = [], [], r["start"], r["times"], 0.0
    n = len(r["spins"])
    for j in range(n + 1):
        if bank < 0.10 - 1e-9:
            break
        if j == 0:
            x = [1, 0, 0, 0, 1, 0, 0]
        else:
            gap = t[j - 1] - t[j - 2] if j >= 2 else 0.0
            x = [0, np.log(j), bank / r["start"] - 1, last, float(j < 2), np.log(max(gap, 1.0)) if j >= 2 else 0.0,
                 np.log1p(t[j - 1] / 60)]
        xs.append(x); ys.append(float(j == n))
        if j < n:
            stake, win = r["spins"][j]
            bank += win - stake
            last = float(win > stake)
    return xs, ys


def fit(X, y, ridge=1e-3):
    """Logistic regression by Newton steps (intercept added)."""
    X = np.c_[np.ones(len(X)), X]
    w = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (p - y) + ridge * w
        H = (X * (p * (1 - p))[:, None]).T @ X + ridge * np.eye(len(w))
        step = np.linalg.solve(H, g)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return w


def predict(w, X):
    return 1 / (1 + np.exp(-np.c_[np.ones(len(X)), X] @ w))


def boot_effect(arm, ctl, rng):
    """arm, ctl: lists of (observed stops, predicted stops) arrays per player -> effect + 95% CI per column."""
    def eff(a, c):
        return np.concatenate(a).mean(0) - np.concatenate(c).mean(0)
    est = eff(arm, ctl)
    bs = [eff([arm[i] for i in rng.integers(len(arm), size=len(arm))], [ctl[i] for i in rng.integers(len(ctl), size=len(ctl))])
          for _ in range(REPS)]
    return est, np.percentile(bs, [2.5, 97.5], axis=0)


def main():
    timed = newall_2022.load_raw() + newall_funstops.load_raw()
    allraw = timed + newall_2023.load_raw()
    split = split_players(r["pid"] for r in allraw if r["arm"] == "control")   # same split as experiments.interventions
    data = []
    for r in timed:
        xs, ys = rows(r)
        if xs:
            data.append(dict(pid=r["pid"], study=r["pid"][:3], group=split.get(r["pid"], r["arm"]),
                             X=np.array(xs), y=np.array(ys)))
    tr = [d for d in data if d["group"] == "train"]
    X, y = np.concatenate([d["X"] for d in tr]), np.concatenate([d["y"] for d in tr])
    ws = {m: fit(X[:, c], y) for m, c in MODELS.items()}
    rng = np.random.default_rng(0)
    out = ["# Predicting the speed-limit trial from control players' pace (ticket #39)\n",
           f"Fit on {len(tr)} training control players ({len(y):,} decisions) of the two Newall studies with bet clock times. "
           "Teacher-forced: every model sees the real history of each held-out player, including how long their spins took. "
           "Spec frozen in issue #39 before scoring delay (the team already knew the published delay result). "
           "Stop chance is per decision (after j spins, j = 0..n).\n",
           "## Pace in the data\n", "| group | players | decisions | median seconds between bets | observed stop chance |", "|---|---|---|---|---|"]
    groups = [("n22", "test", "2022 control (held out)"), ("n22", "delay", "2022 delay: max 1 spin / 60 s"),
              ("fs_", "test", "fun-stops control (held out)"), ("fs_", "yellow", "fun-stops yellow message"),
              ("fs_", "white", "fun-stops white message")]
    sel = {g: [d for d in data if d["study"] == s and d["group"] == k] for s, k, g in groups}
    for g, ds in sel.items():
        Xg = np.concatenate([d["X"] for d in ds])
        gaps = np.exp(Xg[(Xg[:, 0] == 0) & (Xg[:, 4] == 0), 5])
        out.append(f"| {g} | {len(ds)} | {sum(len(d['y']) for d in ds):,} | {np.median(gaps):.0f} | "
                   f"{np.concatenate([d['y'] for d in ds]).mean():.3f} |")
    out += ["\n## Fit on held-out control players (log loss per decision; lower is better)\n",
            "| model | 2022 control | fun-stops control |", "|---|---|---|"]
    for m, c in MODELS.items():
        ll = []
        for g in ("2022 control (held out)", "fun-stops control (held out)"):
            Xg, yg = np.concatenate([d["X"] for d in sel[g]]), np.concatenate([d["y"] for d in sel[g]])
            p = np.clip(predict(ws[m], Xg[:, c]), 1e-6, 1 - 1e-6)
            ll.append(-(yg * np.log(p) + (1 - yg) * np.log(1 - p)).mean())
        out.append(f"| {m} | {ll[0]:.4f} | {ll[1]:.4f} |")
    out += ["\n## Effects: arm minus held-out control of the same study (stop chance per decision, points)\n",
            "| arm | observed | " + " | ".join(MODELS) + " |", "|---|---" + "|---" * len(MODELS) + "|"]
    for arm, ctl in (("2022 delay: max 1 spin / 60 s", "2022 control (held out)"),
                     ("fun-stops yellow message", "fun-stops control (held out)"),
                     ("fun-stops white message", "fun-stops control (held out)")):
        per = lambda ds: [np.c_[d["y"], *[predict(ws[m], d["X"][:, c]) for m, c in MODELS.items()]] for d in ds]
        est, ci = boot_effect(per(sel[arm]), per(sel[ctl]), rng)
        out.append(f"| {arm} | " + " | ".join(f"{100 * e:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"
                                              for e, lo, hi in zip(est, *ci)) + " |")
    w = ws[PRIMARY]
    names = ["intercept", "first decision", "log spins so far", "balance / start - 1", "last spin won",
             "no gap yet (j < 2)", "log seconds between last two bets", "log(1 + minutes since first bet)"]
    keep = [0] + [i + 1 for i in MODELS[PRIMARY]]
    out += [f"\n## {PRIMARY} weights (log-odds)\n", "| feature | weight |", "|---|---|",
            *[f"| {names[i]} | {wi:+.3f} |" for i, wi in zip(keep, w)]]
    text = "\n".join(out) + "\n"
    (ROOT / "outputs" / "pace.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
