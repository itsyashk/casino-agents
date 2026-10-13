"""Etheroll crypto dice (Meng & Fu 2020, real money, Apr-Dec 2017) -> per-player bet-or-quit sequences.

Each bet the player picks a stake (ETH) and a win chance (2-99 %); a win pays Paid_ETH (~ stake x 100 / chance).
A gap of more than 30 min between two of a player's bets starts a new session. Steps per player:
  one step per bet (target: continue + stake bin + chance bin), and one quit step after the last bet
  of every session (target: quit). The first bet of a session has no continue/quit target (coming
  back is a separate decision). Heads: act (0 quit, 1 bet), stake (10 fixed ETH bins), chance (10 bins of 10 %).
Visible info: a bet's outcome only counts as seen by a later decision with a strictly later timestamp.
Bets in the same second are one Ethereum block, so the player could not have seen each other's results.
No bankroll feature: wallet balances are not in the data. Split by player (70/15/15); the last 20%
of each training player's steps are held out as later observations.

Cleaning (see data/dice/etheroll/SOURCE.md):
  - player key = the number after '#' (the text before it is a changing rank label)
  - rows sorted by Date ascending (files are newest first); unresolved (1,859) and pending (2) dropped
  - the 7,155 exact duplicate rows are KEPT as real repeat bets. They never span two files (so they
    are not file-overlap scrape artefacts), and same-second, same-player, same-stake, same-chance groups
    have different results 27% of the time (independence predicts 37%), so most same-block repeats
    are distinct bets. At most ~28% of those groups could be duplicated rows; to drop them use
    d.drop_duplicates(["Date", "Player", "Bet", "Chance", "Result"]) after reading.
"""
import math

import numpy as np
import pandas as pd

from agents.data.common import player, split_players
from agents.paths import DATA

D = DATA / "dice/etheroll/data"
GAP_MIN = 30
STAKE_EDGES = [0.15, 0.25, 0.4, 0.75, 1.5, 3, 6, 12, 30]   # ETH; min bet 0.1
CHANCE_EDGES = [10, 20, 30, 40, 50, 60, 70, 80, 90]        # %
HEADS = ["act", "stake", "chance"]
N_F, N_STATES = 11, 7


def _slog(v):
    return math.copysign(math.log1p(abs(v)), v)


def features(hist, session_start, n_sessions):
    """hist: the player's visible past bets [{"bet", "chance", "net"}]; bets from index session_start
    on belong to the current session; n_sessions = sessions before this one."""
    x = [0.0] * N_F
    x[10] = math.log1p(n_sessions) / 5
    sess = hist[session_start:]
    x[0] = float(not sess)                           # nothing played yet this session
    if not hist:
        return x, 0
    last = hist[-1]
    won = last["net"] > 0
    x[1] = math.log1p(last["bet"])                   # last stake (may be from the previous session)
    x[2] = last["chance"] / 100
    x[3], x[4] = float(won), float(not won)
    x[5] = _slog(last["net"])
    x[6] = math.log1p(len(sess)) / 5
    x[7] = _slog(sum(r["net"] for r in sess))
    streak = 0
    for r in reversed(sess):
        if (r["net"] > 0) != won:
            break
        streak += 1
    x[8 if not won else 9] = min(streak, 10) / 5
    return x, 1 + int(won) + 2 * min(int(last["chance"]) // 34, 2)


def _read():
    d = pd.concat([pd.read_csv(D / f"c{i}.csv", sep=";") for i in range(1, 5)], ignore_index=True)
    d = d[d["Result"].isin(["won", "lost"])].copy()
    d["pid"] = d["Player"].str.extract(r"#\s*(\d+)\s*$")[0].astype(int)
    d["t"] = pd.to_datetime(d["Date"])
    paid = pd.to_numeric(d["Paid_ETH"].str.replace(r"[^0-9.]", "", regex=True), errors="coerce").fillna(0.0)
    d["net"] = np.where(d["Result"] == "won", paid - d["Bet"], -d["Bet"])
    return d.sort_values(["pid", "t"], kind="stable")


def load():
    d = _read()
    split = split_players(d["pid"].unique())
    players, fit_bets = [], []                         # fit_bets: train players' non-late bets (stake decode values)
    for pid, g in d.groupby("pid", sort=False):
        t = g["t"].to_numpy()
        new = np.r_[True, np.diff(t) > np.timedelta64(GAP_MIN, "m")]
        hist, xs, ss, ys, bet_steps = [], [], [], [], []
        seen, start, n_sess = 0, 0, -1
        for i, (bet, ch, net) in enumerate(zip(g["Bet"], g["Chance"], g["net"])):
            if new[i]:
                if i:                                  # quit decision after the previous session, all results seen
                    x, s = features(hist, start, n_sess)
                    xs.append(x); ss.append(s); ys.append([0, -1, -1])
                n_sess, start, seen = n_sess + 1, i, i
            while seen < i and t[seen] < t[i]:
                seen += 1
            x, s = features(hist[:seen], start, n_sess)
            xs.append(x); ss.append(s); bet_steps.append((float(bet), len(xs) - 1))
            ys.append([-1 if new[i] else 1, int(np.digitize(bet, STAKE_EDGES)), int(np.digitize(ch, CHANCE_EDGES))])
            hist.append({"bet": float(bet), "chance": int(ch), "net": float(net),
                         "outcome": "win" if net > 0 else "loss", "session": n_sess})
        x, s = features(hist, start, n_sess)
        xs.append(x); ss.append(s); ys.append([0, -1, -1])
        players.append(player(int(pid), split[pid], xs, ss, ys, hist, hold_late=True))
        if split[pid] == "train":
            fit_bets += [b for b, k in bet_steps if not players[-1]["late"][k]]
    fit_bets = np.asarray(fit_bets)
    sb = np.digitize(fit_bets, STAKE_EDGES)
    meta = {"stake_edges": STAKE_EDGES, "chance_edges": CHANCE_EDGES, "gap_min": GAP_MIN,
            "stake_values": [float(np.median(fit_bets[sb == k])) for k in range(10)]}
    return dict(game="dice", heads=[2, 10, 10], head_names=HEADS, n_features=N_F, n_states=N_STATES,
                players=players, meta=meta)
