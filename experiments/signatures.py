"""Behavioral signatures, computed the same way on human sessions and on simulated ones.

A session is {"rounds": [{"bet", "net", "outcome"}, ...], "quit": True if it ended by choice}.
Effects are differences of means (credits/GBP for bets, probability for quits).

Each signature returns per-session parts (n_sessions, 4) = [sum_a, n_a, sum_b, n_b] and its value is
sum_a/n_a - sum_b/n_b over the pooled parts (plain means use sum_b = 0, n_b = 1). Pooled parts make
bootstrapping over players cheap (experiments/evaluate.py --cv).
"""
import numpy as np


def _mean(v):
    return float(np.mean(v)) if len(v) else float("nan")


def value(parts):
    """Effect from pooled parts (any leading shape; summed over the session axis -2)."""
    p = np.asarray(parts, float).sum(-2)
    with np.errstate(invalid="ignore", divide="ignore"):
        return p[..., 0] / p[..., 1] - p[..., 2] / p[..., 3]


def effect(fn, sessions):
    return float(value(fn(sessions)))


def _diff_parts(sessions, a, b, step):
    """step(session, t, cum) -> value or None for round t; rows [sum_a, n_a, sum_b, n_b]."""
    out = np.zeros((len(sessions), 4))
    for i, s in enumerate(sessions):
        cum = 0.0
        for t, r in enumerate(s["rounds"]):
            cum += r["net"]
            v = step(s, t)
            if v is None:
                continue
            k = 0 if a(r, cum) else 2 if b(r, cum) else None
            if k is not None:
                out[i, k] += v
                out[i, k + 1] += 1
    return out


def bet_change(sessions, a, b):
    """Parts of: mean bet change after rounds matching a(round, cum_net) minus after rounds matching b."""
    return _diff_parts(sessions, a, b, lambda s, t: s["rounds"][t + 1]["bet"] - s["rounds"][t]["bet"]
                       if t + 1 < len(s["rounds"]) else None)


def quit_after(sessions, a, b):
    """Parts of: P(stop right after a round matching a) minus P(stop after one matching b). Bankrupt endings are excluded."""
    def step(s, t):
        last = t == len(s["rounds"]) - 1
        return None if last and not s["quit"] else float(last)
    return _diff_parts(sessions, a, b, step)


def mean_of(f):
    """Parts of the mean of f(session) -> list of values, pooled over sessions."""
    return lambda sessions: np.array([[sum(v := f(s)), len(v), 0.0, 1.0] for s in sessions]).reshape(-1, 4)


def spend_ratio(sessions, start):
    """Total staked / (start + total returned), capped at 1 (Newall's 'proportion bet')."""
    return _mean([min(1.0, sum(r["bet"] for r in s["rounds"]) / (start + sum(r["net"] + r["bet"] for r in s["rounds"])))
                  for s in sessions])


won = lambda r, cum: r["net"] > 0
lost = lambda r, cum: r["net"] < 0
down = lambda r, cum: cum < 0
up = lambda r, cum: cum > 0
near_miss = lambda r, cum: r["outcome"] in ("NMA", "NMB")
full_miss = lambda r, cum: r["outcome"] == "L"
bets = lambda s: [r["bet"] for r in s["rounds"]]

# name -> (function(sessions) -> parts, what humans are expected to show). Labels with " - " are effects (sign checked).
SLOTS = {
    "near-miss bet effect (bet change after NM - after full miss)": (lambda s: bet_change(s, near_miss, full_miss), "> 0 (Palmer 2024)"),
    "bet change after win - after loss": (lambda s: bet_change(s, won, lost), "data"),
    "cumulative-loss effect (bet change when down - when up)": (lambda s: bet_change(s, down, up), "< 0 (Zhang 2024)"),
    "mean bet (credits)": (mean_of(bets), "data"),
}
ROULETTE = {
    "bet change after win - after loss (GBP)": (lambda s: bet_change(s, won, lost), "data"),
    "cumulative-loss effect on bet (down - up, GBP)": (lambda s: bet_change(s, down, up), "< 0 (Zhang 2024)"),
    "P(quit) after loss - after win": (lambda s: quit_after(s, lost, won), "< 0: stay after a loss (Zhang 2024)"),
    "P(quit) when down - when up": (lambda s: quit_after(s, down, up), "> 0: quit sooner when down (Zhang 2024)"),
    "mean spins per session": (mean_of(lambda s: [len(s["rounds"])]), "data"),
    "share still playing at spin 5": (mean_of(lambda s: [float(len(s["rounds"]) >= 5)]), "data"),
    "share still playing at spin 20": (mean_of(lambda s: [float(len(s["rounds"]) >= 20)]), "data"),
    "mean stake (GBP)": (mean_of(bets), "data"),
}
