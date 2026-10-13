"""Banerjee et al. eCasino sessions (blackjack or roulette) -> per-player session sequences.

Session level only: the operator's round-level bets and card decisions are not public.
Step k = session k of a player, seeing only sessions < k. Three targets, each a decile bin
(edges from training players):
  gap    - hours since the previous session ("time to return"; no target for the first session)
  stake  - average stake per round in the session
  rounds - rounds played before stopping (the session-level quit signal)
The last 20% of each training player's sessions are held out as "later observations".

Cleaning (see data/sessions/SOURCE.md):
  - uses the pre-filter session_df.csv so each player's first session is the first step
    (the analysis files drop it); key is (game, player_id) and ids are never linked across games
  - sessions are ordered by session_start
"""
import numpy as np
import pandas as pd

from agents import features as F
from agents.data.common import player, split_players
from agents.paths import DATA

D = DATA / "sessions/banerjee-2026-return/CDA_Code/data_preprocessing/data"
HEADS = ["gap", "stake", "rounds"]


def _bins(values):
    edges = np.quantile(values, np.linspace(0.1, 0.9, 9))
    idx = np.digitize(values, edges)
    return edges.tolist(), [float(np.median(values[idx == k])) if (idx == k).any() else float(edges[min(k, 8)]) for k in range(10)]


def load(game):
    d = pd.read_csv(D / game / "session_df.csv").sort_values(["player_id", "session_start", "session_id"])
    d["per_round"] = d["session_stake"] / d["session_dur_round_num"].clip(lower=1)
    split = split_players(d["player_id"].unique())
    train = d[d["player_id"].map(split) == "train"]
    meta = {"game": game}
    for h, col in zip(HEADS, ["session_gap_hr", "per_round", "session_dur_round_num"]):
        meta[h + "_edges"], meta[h + "_values"] = _bins(train[col].dropna().to_numpy(float))
    players = []
    for pid, g in d.groupby("player_id"):
        hist, xs, ss, ys = [], [], [], []
        for gap, stake, per_round, n, net in zip(g["session_gap_hr"], g["session_stake"], g["per_round"],
                                                 g["session_dur_round_num"], g["net_outcome"]):
            x, s = F.session(hist)
            xs.append(x); ss.append(s)
            ys.append([-1 if pd.isna(gap) else int(np.digitize(gap, meta["gap_edges"])),
                       int(np.digitize(per_round, meta["stake_edges"])), int(np.digitize(n, meta["rounds_edges"]))])
            hist.append({"stake": float(stake), "rounds": int(n), "net": float(net),
                         "gap_hr": None if pd.isna(gap) else float(gap)})
        players.append(player(int(pid), split[pid], xs, ss, ys, hist, hold_late=True))
    name = "blackjack" if game == "blackjack" else "roulette_sessions"
    return dict(game=name, heads=[10, 10, 10], head_names=HEADS, n_features=F.SESSION_F,
                n_states=F.SESSION_STATES, players=players, meta=meta)
