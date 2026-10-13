"""Banerjee et al. eCasino sessions (blackjack or roulette) -> per-player session sequences.

Session level only: the operator's round-level bets and card decisions are not public.
Step k = session k of a player, seeing only sessions < k. Three targets, each a decile bin
(edges from training players' non-late sessions, fit_bins):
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


def _raw(hist):
    """(T, 3) gap / per-round stake / rounds per session; gap is NaN for the first session."""
    return np.array([[np.nan if s["gap_hr"] is None else s["gap_hr"], s["stake"] / max(s["rounds"], 1), s["rounds"]]
                     for s in hist], float)


def fit_bins(task):
    """Fit decile edges on training players' non-late sessions only, then set every player's targets.
    Call again after re-splitting players (cross-validation)."""
    fit = np.concatenate([_raw(p["rounds"])[~p["late"]] for p in task["players"] if p["split"] == "train"])
    for h, col in zip(HEADS, fit.T):
        task["meta"][h + "_edges"], task["meta"][h + "_values"] = _bins(col[~np.isnan(col)])
    for p in task["players"]:
        r = _raw(p["rounds"])
        p["y"] = np.stack([np.digitize(r[:, i], task["meta"][h + "_edges"]) for i, h in enumerate(HEADS)], 1)
        p["y"][np.isnan(r[:, 0]), 0] = -1


def load(game):
    d = pd.read_csv(D / game / "session_df.csv").sort_values(["player_id", "session_start", "session_id"])
    split = split_players(d["player_id"].unique())
    players = []
    for pid, g in d.groupby("player_id"):
        hist, xs, ss = [], [], []
        for gap, stake, n, net in zip(g["session_gap_hr"], g["session_stake"], g["session_dur_round_num"], g["net_outcome"]):
            x, s = F.session(hist)
            xs.append(x); ss.append(s)
            hist.append({"stake": float(stake), "rounds": int(n), "net": float(net),
                         "gap_hr": None if pd.isna(gap) else float(gap)})
        players.append(player(int(pid), split[pid], xs, ss, [[-1] * 3] * len(xs), hist, hold_late=True))
    name = "blackjack" if game == "blackjack" else "roulette_sessions"
    task = dict(game=name, heads=[10, 10, 10], head_names=HEADS, n_features=F.SESSION_F,
                n_states=F.SESSION_STATES, players=players, meta={"game": game})
    fit_bins(task)
    return task
