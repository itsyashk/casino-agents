"""Self-check for the day memory: python -m experiments.addiction.selfcheck"""
from experiments.addiction.run import day_line

# Hand-built day: lost 510 at the table, took 510 out at the ATM to keep playing.
line = day_line(3, True, "roulette", 100, 510, 8, -510)
assert "down $510" in line and "ATM" in line and "$510 out" in line, line
assert "up $0" not in line and "down $0" not in line, line
assert "up $200" in day_line(1, True, "craps", 50, 0, 4, 200)
assert day_line(2, False, None, 0, 0, 0, 0) == "Day 2: did not go to the casino."
print("ok:", line)

# Loss-chasing baseline: a flat bettor (stake 10, balance 100 -> 90 -> 80) scores above 0 raw, but 0 once adjusted.
from experiments.addiction.metrics import score

def _bet(stake, chips, net):
    return dict(kind="bet", day=1, stake=stake, chips_before=chips, net=net, edge=2.7, game="roulette")

run = dict(person="x", game="roulette", logic=1, risk=1, pgsi=None, days=[dict(go=True, owed=0)],
           rounds=[_bet(10, 100, -10), _bet(10, 90, -10), _bet(10, 80, -10)])
s = score(run)
assert s["loss_chasing"] > 0 and abs(s["loss_chasing_adj"]) < 1e-9, s
run["rounds"][1]["stake"] = 20   # doubles the stake after a loss
assert score(run)["loss_chasing_adj"] > 0
print("ok: flat bettor adjusted loss chasing =", round(s["loss_chasing_adj"], 3))
