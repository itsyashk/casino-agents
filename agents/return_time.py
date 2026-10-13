"""Return-time model: how many hours a player stays away after a session, given how that session went.

Fit on Banerjee eCasino sessions (data/sessions/SOURCE.md), **training players only** (same 70/15/15 player
split as the house brains, agents/data/common.py) and only their first 80% of sessions (later observations
held out). Key is (game, player_id); ids are never linked across games.

Model: empirical quantiles of session_gap_hr conditioned on the previous session's net outcome, binned by
sign and size. Size = net / stake of that session (scale-free, so sim chips and EUR compare), cut at the
training median of each sign:
  big_loss | small_loss | even | small_win | big_win
Sampling draws a uniform quantile and interpolates (inverse empirical CDF).

    python -m agents.return_time        # fit -> checkpoints/return_time.json, print the human summary
"""
import json

import numpy as np

from agents.paths import CHECKPOINTS, DATA

D = DATA / "sessions/banerjee-2026-return/CDA_Code/data_preprocessing/data"
FILES = {"blackjack": "blackjack/session_df.csv", "roulette": "roulette/session_df.csv",
         "slots": "slots/session_df_final.csv"}   # pre-filter files: every session, gap NA on the first
OUT = CHECKPOINTS / "return_time.json"
BINS = ["big_loss", "small_loss", "even", "small_win", "big_win"]
Q = np.linspace(0, 100, 101)


def bin_of(net, stake, cuts):
    """Bin name for a session with this net outcome and total stake. cuts = (loss median, win median) of net/stake."""
    if not net or not stake:
        return "even"
    r = net / stake
    if r < 0:
        return "big_loss" if r <= cuts[0] else "small_loss"
    return "big_win" if r >= cuts[1] else "small_win"


def fit_game(path):
    import pandas as pd
    from agents.data.common import LATE, split_players

    d = pd.read_csv(path, usecols=["player_id", "session_start", "session_id", "session_gap_hr",
                                   "prev_net_outcome", "prev_stake", "session_dur_round_num"])
    d = d.sort_values(["player_id", "session_start", "session_id"])
    split = split_players(d["player_id"].unique())
    d = d[d["player_id"].map(split) == "train"]
    order = d.groupby("player_id").cumcount()
    d = d[order < np.ceil(LATE * d.groupby("player_id")["player_id"].transform("size"))]   # drop later obs
    rounds = float(d["session_dur_round_num"].median())
    d = d.dropna(subset=["session_gap_hr", "prev_net_outcome", "prev_stake"])
    r = d["prev_net_outcome"] / d["prev_stake"].where(d["prev_stake"] > 0)
    cuts = (float(r[r < 0].median()), float(r[r > 0].median()))
    b = [bin_of(n, s, cuts) for n, s in zip(d["prev_net_outcome"], d["prev_stake"])]
    gap = d["session_gap_hr"].to_numpy(float)
    b = np.array(b)
    win, loss = gap[np.isin(b, ["small_win", "big_win"])], gap[np.isin(b, ["small_loss", "big_loss"])]
    return {"cuts": cuts,
            "quantiles": {k: np.percentile(gap[b == k], Q).round(4).tolist() for k in BINS if (b == k).sum() >= 20},
            "n": {k: int((b == k).sum()) for k in BINS},
            "human": {"mean_win": float(win.mean()), "mean_loss": float(loss.mean()),
                      "median_win": float(np.median(win)), "median_loss": float(np.median(loss)),
                      "n_win": len(win), "n_loss": len(loss), "median_rounds": rounds,
                      "players": int(d["player_id"].nunique())}}


def fit():
    model = {g: fit_game(D / f) for g, f in FILES.items() if (D / f).exists()}
    if model:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(model, indent=1))
    return model


class ReturnTime:
    """Load (or fit once) the model. `ok` is False when neither the cache nor the data exists."""

    def __init__(self):
        self.model = json.loads(OUT.read_text()) if OUT.exists() else fit()
        self.ok = bool(self.model)

    def sample(self, game, net, stake, rng):
        """-> (hours, bin). rng: random.Random. Poker has no return-time data: it draws from a random house game."""
        m = self.model.get(game) or self.model[rng.choice(sorted(self.model))]
        b = bin_of(net, stake, m["cuts"])
        q = m["quantiles"].get(b) or next(iter(m["quantiles"].values()))   # bin too rare in training: any bin
        u = rng.random() * 100
        i = min(int(u), 99)
        return q[i] + (q[i + 1] - q[i]) * (u - i), b


if __name__ == "__main__":
    for g, m in fit().items():
        h = m["human"]
        print(f"{g:10} players {h['players']:5}  mean gap after win {h['mean_win']:7.1f} h / loss {h['mean_loss']:7.1f} h"
              f"  median {h['median_win']:5.1f} / {h['median_loss']:5.1f} h  cuts {m['cuts'][0]:+.3f} {m['cuts'][1]:+.3f}"
              f"  n {m['n']}")
    print(f"wrote {OUT}")
