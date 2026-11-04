"""Roulette task: Newall 2022 + 2023 spins -> per-player stake-or-quit decisions.

Decision t happens before spin t+1, seeing spins <= t and the current balance.
Target: 0 = quit (stop voluntarily), k = stake of k chips (1 chip = GBP 0.10, max 20).
After the last spin there is a quit decision unless the balance is below one chip
(bankrupt: forced stop, no decision). Players who never spun quit at t = 0.

Control-arm players of both studies are split train/val/test by player. Intervention arms
(delay, banner, popup) are never trained on: their split is the arm name.
Sessions are single visits, so there is no "later observation" hold-out here: the quit
decision is always the last step, and holding out late steps would hide every quit.

load(raw) builds the same task from any list of Newall raw participants (fun stops,
experiments/interventions.py); meta "start" is then the given reference balance.
"""
from agents import features as F
from agents.data import newall_2022, newall_2023
from agents.data.common import player, split_players

CHIP = 0.10


def load(raw=None, start=newall_2023.START):
    raw = newall_2022.load_raw() + newall_2023.load_raw() if raw is None else raw
    split = split_players(r["pid"] for r in raw if r["arm"] == "control")
    players = []
    for r in raw:
        bank, rounds, xs, ss, ys = r["start"], [], [], [], []
        for stake, win in r["spins"]:
            x, s = F.roulette(rounds, bank, r["start"], CHIP)
            xs.append(x); ss.append(s); ys.append(F.roulette_chips(stake, CHIP))
            net = win - stake
            bank += net
            rounds.append({"bet": stake, "net": net, "outcome": "win" if net > 0 else "loss"})
        quit = bank >= CHIP - 1e-9
        if quit:
            x, s = F.roulette(rounds, bank, r["start"], CHIP)
            xs.append(x); ss.append(s); ys.append(F.QUIT)
        players.append(player(r["pid"], split.get(r["pid"], r["arm"]), xs, ss, ys, rounds, hold_late=False,
                              arm=r["arm"], start=r["start"], quit=quit))
    returns = [rd["net"] / rd["bet"] + 1 for p in players if p["split"] == "train" for rd in p["rounds"]]
    return dict(game="roulette", heads=[1 + F.ROULETTE_CHIPS], head_names=["quit_or_stake"],
                n_features=F.ROULETTE_F, n_states=F.ROULETTE_STATES, players=players,
                meta={"chip": CHIP, "start": start, "returns": returns})
