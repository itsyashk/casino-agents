"""Newall et al. 2022 speed-of-play roulette RCT -> raw spin lists per participant.

Arms: "control" (normal speed) and "delay" (at most 1 spin per 60 s). Only control is used
for training; delay is a held-out intervention (a model with no notion of time predicts no effect).

Cleaning (see data/roulette/newall-2022-speed-of-play/SOURCE.md):
  - analysis sample = progress == "outro" and exp_cond in {normal, delay} (N = 1,002)
  - the 4 bet rows from 2 non-sample participants are dropped
  - participants with 0 bets are kept (they quit before the first spin)
  - total_amt_bet is negative: stake = abs(); start balance = 4
"""
import pandas as pd

from agents.paths import DATA

D = DATA / "roulette/newall-2022-speed-of-play/data"
START = 4.0


def clock(s):
    """'HH:MM:SS' bet times -> seconds since the first bet (a midnight crossing adds a day)."""
    t = pd.to_timedelta(s).dt.total_seconds().to_numpy()
    t = t + 86400 * (pd.Series(t).diff() < 0).cumsum().to_numpy()
    return list(t - t[0])


def load_raw():
    p = pd.read_csv(D / "participants_anon.csv")
    p = p[(p["progress"] == "outro") & p["exp_cond"].isin(["normal", "delay"])]
    b = pd.read_csv(D / "bets_anon.csv").sort_values(["ppt_id", "bet_no"])
    spins = {k: list(zip(-g["total_amt_bet"], g["win"])) for k, g in b.groupby("ppt_id")}
    times = {k: clock(g["bet_time"]) for k, g in b.groupby("ppt_id")}
    return [dict(pid="n22_" + k, arm="control" if c == "normal" else "delay", start=START, spins=spins.get(k, []),
                 times=times.get(k, []))
            for k, c in zip(p["ppt_id"], p["exp_cond"])]
