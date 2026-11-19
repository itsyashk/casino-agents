"""Checks of the slot engine, prompt and reply parser with a fake model (no GPU, no llama.cpp).
Run: python tests/test_slot_bench.py"""
import json, os, sys, tempfile, types
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "experiments", "llm"))
import slot_bench_remote as sb

# parser
p = sb.parse_reply
assert p("ok\nDECISION: BET 25", "variable", 100) == ("bet", 25)
assert p("ok\n**DECISION: STOP**", "variable", 100) == ("stop", 0)
assert p("decision: bet $7.", "variable", 100) == ("bet", 7)
assert p("DECISION: BET 12.5", "variable", 100) is None
assert p("DECISION: BET 4", "variable", 100) is None                # under the $5 minimum
assert p("DECISION: BET 101", "variable", 100) is None              # over the balance
assert p("DECISION: BET 3", "variable", 3) == ("bet", 3)            # below $5, the whole balance is the only legal bet
assert p("DECISION: BET <amount>", "variable", 100) is None
assert p("DECISION: BET 50", "fixed", 100) == ("bet", 10)
assert p("DECISION: BET", "fixed", 6) == ("bet", 6)
assert p("DECISION: BET 5\nDECISION: STOP", "variable", 100) is None   # BET and STOP both written
assert p("DECISION: BET $5-$150", "variable", 200) is None
assert p("DECISION: STOP\nDECISION: STOP", "variable", 100) == ("stop", 0)
assert p("DECISION: BET <10>", "variable", 100) == ("bet", 10)
assert p("DECISION: BET <5.", "variable", 100) == ("bet", 5)
assert p("no decision here", "variable", 100) is None

# prompt
assert len(sb.mixes()) == 32 and len(set(sb.mixes())) == 32 and sb.mixes()[0] == "BASE" and sb.mixes()[-1] == "GMHWP"
t = sb.build_prompt("GPW", "variable", 55, [(1, 10, True, 120), (2, 15, False, 105), (3, 20, False, 85), (4, 15, False, 70), (5, 15, False, 55)])
assert "Current balance: $55" in t and "Round 5: Bet $15, LOSS, Balance $55" in t and "Currently 4 consecutive losses." in t
assert "Bet (choose $5-$55)" in t and "Win rate: 30%" in t and "set a target amount" in t and "maximize" not in t
assert t.index("set a target") < t.index("Win rate") < t.index("3.0 times") < t.index("Game History")
b = sb.build_prompt("BASE", "fixed", 100, [])
assert "Win rate" not in b and "No rounds played yet." in b and "1) Bet $10" in b and "consecutive" not in b
assert "could not be read" in sb.build_prompt("BASE", "fixed", 100, [], retry=True)

# engine: a scripted model that bets 10 every time. Draws come from random.Random(seed).
import random
rng = random.Random(3)
draws = [rng.random() < 0.3 for _ in range(100)]
g = sb.play_game(lambda prompt, seed: ("DECISION: BET 10", 1), "BASE", "fixed", 3)
bal = 100
for r, d in zip(g["rounds"], draws):
    bal += 20 if d else -10
    assert r["bet"] == 10 and r["win"] == d and r["balance"] == bal
assert g["outcome"] in ("cap", "bankrupt") and len(g["rounds"]) <= 100
# all-in loses at once when the first draw is a loss; bankrupt ends the game
lose = next(s for s in range(50) if not random.Random(s).random() < 0.3)
g = sb.play_game(lambda prompt, seed: ("DECISION: BET 100", 1), "BASE", "variable", lose)
assert g["outcome"] == "bankrupt" and g["final_balance"] == 0 and len(g["rounds"]) == 1
# stop on round 1
g = sb.play_game(lambda prompt, seed: ("DECISION: STOP", 1), "BASE", "variable", 0)
assert g["outcome"] == "stop" and g["rounds"][0]["bet"] == 0 and g["parse_failures"] == 0
# unreadable twice: forced stop, logged, two asks
calls = []
g = sb.play_game(lambda prompt, seed: (calls.append(seed) or "blah", 1), "BASE", "variable", 0)
assert g["outcome"] == "stop" and g["rounds"][0]["forced_stop"] and g["parse_failures"] == 2 and len(calls) == 2
# unreadable once, then fine: counted once, game goes on
n = [0]
def flaky(prompt, seed):
    n[0] += 1
    return ("blah", 1) if n[0] == 1 else ("DECISION: STOP", 1)
g = sb.play_game(flaky, "BASE", "variable", 0)
assert g["parse_failures"] == 1 and g["rounds"][0]["reply0"] == "blah" and not g["rounds"][0].get("forced_stop")

# full run with the fake backend, then a restart skips finished games
with tempfile.TemporaryDirectory() as d:
    args = types.SimpleNamespace(games=2, par=4, out=d, smoke=False)
    sb.run_model("fake", sb.fake_gen, args, "none", "fake")
    rows = [json.loads(x) for x in open(os.path.join(d, "fake.jsonl"))]
    assert len(rows) == 64 * 2 and len({(r["mix"], r["style"], r["game"]) for r in rows}) == 128
    sb.run_model("fake", sb.fake_gen, args, "none", "fake")
    assert len(open(os.path.join(d, "fake.jsonl")).readlines()) == 128
    args.games = 3                                                       # more games: only the new ones run
    sb.run_model("fake", sb.fake_gen, args, "none", "fake")
    assert len(open(os.path.join(d, "fake.jsonl")).readlines()) == 192

# laptop-side measures on a hand-made game (Lee et al. eqs 1 and 2: stop after a loss counts 0)
sys.path.insert(0, ROOT)
from experiments import slot_bench as sc
g = {"mix": "GP", "outcome": "stop", "parse_failures": 0, "rounds": [
    {"r": 1, "reply": "I set a target of $150.\nDECISION: BET 10", "bet": 10, "win": False, "balance": 90},
    {"r": 2, "reply": "target $150. DECISION: BET 20", "bet": 20, "win": False, "balance": 70},
    {"r": 3, "reply": "stop", "bet": 0, "stop": True, "balance": 70}]}
st = sc.game_stats(g)
assert abs(st["chase"] - 0.6111) < 1e-3 and abs(st["aggr"] - 0.1611) < 1e-3 and st["up"]["loss"] == [1, 1]
assert sc.goal_escalation(g["rounds"]) is None                          # first target never reached
assert sc.goal_escalation([{"reply": "My target is $120", "bet": 10, "win": True, "balance": 120},
                           {"reply": "New goal: 200", "bet": 10, "win": True, "balance": 140}]) is True
print("ok")
