"""Behavioral signatures, computed the same way on human sessions and on simulated ones.

A session is {"rounds": [{"bet", "net", "outcome"}, ...], "quit": True if it ended by choice}.
Effects are differences of means (credits/GBP for bets, probability for quits).
"""
import numpy as np


def _mean(v):
    return float(np.mean(v)) if len(v) else float("nan")


def bet_change(sessions, a, b):
    """Mean bet change after rounds matching a(round, cum_net) minus after rounds matching b."""
    da, db = [], []
    for s in sessions:
        r, cum = s["rounds"], 0.0
        for t in range(len(r) - 1):
            cum += r[t]["net"]
            d = r[t + 1]["bet"] - r[t]["bet"]
            if a(r[t], cum):
                da.append(d)
            elif b(r[t], cum):
                db.append(d)
    return _mean(da) - _mean(db)


def quit_after(sessions, a, b):
    """P(stop right after a round matching a) minus P(stop after one matching b). Bankrupt endings are excluded."""
    qa, qb = [], []
    for s in sessions:
        r, cum = s["rounds"], 0.0
        for t in range(len(r)):
            last = t == len(r) - 1
            if last and not s["quit"]:
                continue
            cum += r[t]["net"]
            if a(r[t], cum):
                qa.append(last)
            elif b(r[t], cum):
                qb.append(last)
    return _mean(qa) - _mean(qb)


def survival(sessions, k):
    """Share of sessions with at least k rounds."""
    return _mean([len(s["rounds"]) >= k for s in sessions])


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

# name -> (function(sessions) -> value, what humans are expected to show)
SLOTS = {
    "near-miss bet effect (bet change after NM - after full miss)": (lambda s: bet_change(s, near_miss, full_miss), "> 0 (Palmer 2024)"),
    "bet change after win - after loss": (lambda s: bet_change(s, won, lost), "data"),
    "cumulative-loss effect (bet change when down - when up)": (lambda s: bet_change(s, down, up), "< 0 (Zhang 2024)"),
    "mean bet (credits)": (lambda s: _mean([r["bet"] for x in s for r in x["rounds"]]), "data"),
}
ROULETTE = {
    "bet change after win - after loss (GBP)": (lambda s: bet_change(s, won, lost), "data"),
    "cumulative-loss effect on bet (down - up, GBP)": (lambda s: bet_change(s, down, up), "< 0 (Zhang 2024)"),
    "P(quit) after loss - after win": (lambda s: quit_after(s, lost, won), "< 0: stay after a loss (Zhang 2024)"),
    "P(quit) when down - when up": (lambda s: quit_after(s, down, up), "> 0: quit sooner when down (Zhang 2024)"),
    "mean spins per session": (lambda s: _mean([len(x["rounds"]) for x in s]), "data"),
    "share still playing at spin 5": (lambda s: survival(s, 5), "data"),
    "share still playing at spin 20": (lambda s: survival(s, 20), "data"),
    "mean stake (GBP)": (lambda s: _mean([r["bet"] for x in s for r in x["rounds"]]), "data"),
}
