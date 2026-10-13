"""Palmer et al. 2024 Study 3 (online slots, bet 1-5 credits) -> one 60-spin bet sequence per player.

Decision t = the bet on spin t, predicted from spins < t (bets, outcomes, cumulative net).
Outcomes are a fixed sequence that does not depend on bets, so free generation can replay
each player's recorded outcomes. No voluntary stopping: everyone plays 60 spins.

Cleaning (see data/slots/palmer-2024-near-miss/SOURCE.md):
  - read with utf-8-sig (BOM), trial column is "Trial Number"
  - one blank bet (PID 244, trial 60) is forward-filled
  - all 219 posted PIDs are used: the paper's n=172 exclusion cannot be reproduced from the file
"""
import pandas as pd

from agents import features as F
from agents.data.common import player, split_players
from agents.paths import DATA

CSV = DATA / "slots/palmer-2024-near-miss/Study 3 Data.csv"


def load():
    d = pd.read_csv(CSV, encoding="utf-8-sig").sort_values(["PID", "Trial Number"])
    d["Round Bet"] = d.groupby("PID")["Round Bet"].ffill()
    split = split_players(d["PID"].unique())
    players = []
    for pid, g in d.groupby("PID"):
        rounds, xs, ss, ys = [], [], [], []
        for bet, out in zip(g["Round Bet"].astype(int), g["Trial.Outcome"]):
            x, s = F.slots(rounds)
            xs.append(x); ss.append(s); ys.append(bet - 1)
            rounds.append({"bet": bet, "outcome": out, "net": F.slot_net(bet, out)})
        players.append(player(int(pid), split[pid], xs, ss, ys, rounds, hold_late=True))
    return dict(game="slots", heads=[F.SLOT_BETS], head_names=["bet"], n_features=F.SLOTS_F,
                n_states=F.SLOTS_STATES, players=players, meta={"start": 500})
