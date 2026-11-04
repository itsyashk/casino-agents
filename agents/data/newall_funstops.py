"""Newall et al. 2022 "when the fun stops, stop" roulette RCT (Lancet Public Health, Exp 2) -> spins / roulette task.

Arms (exp_cond): none -> "control" (no message), "yellow" and "white" (message logo colour).
Only control is trained on; yellow / white are held-out intervention arms (the paper found no
protective effect of the message).

Cleaning (see data/roulette/newall-2022-fun-stops/SOURCE.md and the authors' e2_bayesian_analysis.Rmd):
  - analysis sample = exp_cond not NULL (all reached the end, all have >= 7/10 captchas),
    minus the authors' two exclusions P0181 (one bet missing) and P1476 (questionnaire missing) -> N = 1,500
  - players who reached the game but never spun have no bet rows: kept as 0 spins (they quit at t = 0)
  - total_amt_bet is negative: stake = abs(); start balance GBP 3; stakes GBP 0.10-1.00 (1-10 chips)

load() builds the roulette task with newall_roulette.load(raw); pass a mix of Newall raw lists there
to pool studies (experiments/interventions.py).
"""
import pandas as pd

from agents.data import newall_2022, newall_roulette
from agents.paths import DATA

D = DATA / "roulette/newall-2022-fun-stops/data"
START = 3.0
ARMS = {"none": "control", "yellow": "yellow", "white": "white"}
EXCLUDE = {"P0181", "P1476"}


def load_raw():
    p = pd.read_csv(D / "participants_anon.csv")
    p = p[p["exp_cond"].isin(list(ARMS)) & ~p["ppt_id"].isin(EXCLUDE)]
    b = pd.read_csv(D / "bets_anon.csv").sort_values(["ppt_id", "bet_no"])
    spins = {k: list(zip(-g["total_amt_bet"], g["win"])) for k, g in b.groupby("ppt_id")}
    times = {k: newall_2022.clock(g["bet_time"]) for k, g in b.groupby("ppt_id")}
    return [dict(pid="fs_" + k, arm=ARMS[c], start=START, spins=spins.get(k, []), times=times.get(k, []))
            for k, c in zip(p["ppt_id"], p["exp_cond"])]


def load():
    return newall_roulette.load(load_raw(), START)
