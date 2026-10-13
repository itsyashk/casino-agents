"""Newall et al. 2023 "take time to think" roulette RCT -> raw spin lists per participant.

Arms: control (no message), banner, popup. Only control is used for training; the two
message arms are the held-out intervention test (the paper found no credible effect).

Cleaning (see data/roulette/newall-2023-take-time-to-think/SOURCE.md):
  - keep analysed == 1 (drops test ids 1-3, the duplicate 2287/2309, incomplete, captcha < 2) -> 2,278
  - the roulette CSV has 12 header names but 13 fields: read with explicit names
  - money columns are strings with a pound sign; rows are not sorted by bet_no
  - analysed participants with 0 spins are kept (they quit before the first spin)
"""
import pandas as pd

from agents.paths import DATA

D = DATA / "roulette/newall-2023-take-time-to-think"
START = 5.0
ARMS = {0: "control", 1: "banner", 2: "popup"}
COLS = ["id", "ppt_id", "bet_no", "play_ms", "old_bonus", "total_stake", "win_number", "winnings",
        "new_bonus", "average_odds", "total_numbers_bet", "num_tokens", "payoffs"]


def _money(s):
    return pd.to_numeric(s.astype(str).str.replace(r"[^0-9.\-]", "", regex=True))


def load_raw():
    p = pd.read_csv(D / "participants_conditions.csv")
    p = p[p["analysed"] == 1]
    r = pd.read_csv(D / "raw/data/roulette_2022-04-08.csv", names=COLS, skiprows=1, encoding="utf-8")
    r = r[r["ppt_id"].isin(p["ppt_id"])].sort_values(["ppt_id", "bet_no"])
    spins = {k: list(zip(_money(g["total_stake"]), _money(g["winnings"]))) for k, g in r.groupby("ppt_id")}
    return [dict(pid=f"n23_{k}", arm=ARMS[c], start=START, spins=spins.get(k, []))
            for k, c in zip(p["ppt_id"], p["expt_cond"])]
