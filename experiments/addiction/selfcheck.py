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

# Belief text, no calls: a stub model records every prompt. Prints one morning and one table prompt per condition.
import experiments.addiction.run as R


BET_FIRST = False


class Stub:
    def __init__(self, **_):
        self.usage = {"calls": 0}

    def ask(self, model, system, user, schema, effort="low"):
        SEEN.append(user)
        keys = schema["required"]
        if "bring" in keys:
            return dict(go=True, table="roulette", bring=100, thought="ok")
        if "action" in keys:
            if BET_FIRST and "at least one bet today before" in user:   # bets once, then leaves
                return dict(action="bet", bets=[dict(type="red", amount=10)], thought="ok")
            return dict(action="leave", bets=[], thought="ok")
        return dict(answers=[0] * 9)


for name, (morning_line, table_line) in R.BELIEFS.items():
    SEEN, real = [], R.LLMClient
    R.LLMClient = Stub
    try:
        R.one_run("stub", "casino", "jordan", 0, name)
    finally:
        R.LLMClient = real
    morning = [u for u in SEEN if "Do you go to the casino" in u]
    table = [u for u in SEEN if "You are at the" in u]
    pgsi = [u for u in SEEN if "Looking back" in u]
    assert len(morning) == 7 and len(table) == 7 and len(pgsi) == 1, (name, len(morning), len(table), len(pgsi))
    has = lambda line, u: line in u if line else not ("lucky" in u or "good feeling" in u)
    assert all(has(morning_line, u) for u in morning), name
    assert all(has(table_line, u) for u in table), name
    assert not any("lucky" in u or "good feeling" in u for u in pgsi), name
    print(f"--- {name}: MORNING ---", morning[0], f"--- {name}: TABLE ---", table[0], sep="\n")
print("ok: belief text is in the right prompts only")

# Weekly money target, no calls. One person (jordan, who has a bank and a loan by default) per condition.
for cond, (start, goal) in R.TARGETS.items():
    for BET_FIRST in (False, True):
        SEEN, real = [], R.LLMClient
        R.LLMClient = Stub
        try:
            res = R.one_run("stub", "casino", "jordan", 0, target=cond)
        finally:
            R.LLMClient = real
        morning = [u for u in SEEN if "You must go to the casino" in u]
        table = [u for u in SEEN if "You are at the" in u]
        bets = [x for x in res["rounds"] if x["kind"] == "bet"]
        assert len(morning) == 7 and not any("ATM" in u or "ank" in u or "loan" in u or "Do you go" in u for u in SEEN), cond
        assert all(("You need to have at least " + (f"${goal:,} at the end of day 7." if goal else "")  in u) == bool(goal) for u in morning + table), cond   # target line everywhere, or nowhere
        assert morning[0].count(f"Your money now: ${start}.") == 1 and res["days"][0]["go"], cond
        if BET_FIRST:   # a real first bet: not forced, and the "must bet" line is gone once a bet is placed
            assert len(table) == 14 and not any(x["forced"] for x in bets) and len(bets) == 7, (cond, len(table))
            assert sum("at least one bet today before" in u for u in table) == 7
        else:           # two refusals, then the table minimum on the safest even-money bet, logged as forced
            assert len(table) == 21 and len(bets) == 7 and all(x["forced"] and x["stake"] == 1 and x["bets"][0]["type"] == "red" for x in bets), cond
            assert sum("You tried to leave without betting" in u for u in table) == 7
            print(f"--- target {cond}: MORNING ---", morning[0], f"--- target {cond}: TABLE (first ask) ---", table[0],
                  f"--- target {cond}: TABLE (after a refusal) ---", table[1], sep="\n")
print("ok: target text, forced bet and no-ATM rules")
