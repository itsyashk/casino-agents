"""Smoke test for the LLM brains. Offline by default (no API calls).

  python -m agents.llm.smoke_test          # offline + stubbed-model checks, free
  python -m agents.llm.smoke_test --live   # plus at most 5 real API calls (needs ANTHROPIC_API_KEY)
"""
import sys

from agents.brain import Observation
from agents.llm import client
from agents.llm.deliberate import DeliberateLLMBrain
from agents.llm.single import SingleLLMBrain

HIST = [{"bet": 2, "outcome": "L", "net": -2}, {"bet": 3, "outcome": "NMA", "net": -3}]
OBS = {
    "slots": Observation("slots", 95, HIST, {"bets": [1, 2, 3, 4, 5]}),
    "roulette": Observation("roulette", 40, [{"bet": 5, "outcome": "win", "net": 5}], {"min_bet": 1, "max_bet": 50}),
    "blackjack": Observation("blackjack", 0.5, [], {"min_bet": 1, "max_bet": 100}),  # broke -> must quit
    "poker": Observation("poker", 200, [], {"actions": ["fold", "call", "raise"], "min_raise": 4, "max_raise": 200},
                         {"hole": ["Ah", "Kd"], "board": [], "pot": 3, "to_call": 2, "position": "BTN"}),
}


class StubGut:
    trained = True
    def reset(self, game, bankroll): pass
    def act(self, obs): from agents.brain import Action; return Action("bet", 2)


def offline_checks():
    for brain in (SingleLLMBrain(), DeliberateLLMBrain()):
        brain.llm._client = brain.llm._cli = None  # force offline even if a key is set
        for game, obs in OBS.items():
            brain.reset(game, obs.bankroll)
            a = brain.act(obs)
            assert a.thought.startswith("offline"), a
            print(f"  offline {brain.name:5} {game:9} -> {a.kind} {a.amount:g}")
    assert DeliberateLLMBrain().act(OBS["slots"]).kind == "bet"
    print("offline: ok")


def stubbed_checks():
    """Pretend the model answered, to exercise validation + override counting without spending."""
    lou = SingleLLMBrain()
    lou.llm.ask = lambda *a, **k: {"kind": "bet", "amount": 9, "thought": "test"}
    a = lou.act(OBS["slots"])
    assert (a.kind, a.amount) == ("bet", 5), a  # 9 snapped to the max legal bet
    lou.llm.ask = lambda *a, **k: {"kind": "raise", "amount": 1, "thought": "test"}
    assert lou.act(OBS["poker"]).amount == 4  # clamped up to min_raise
    lou.llm.ask = lambda *a, **k: {"kind": "check", "amount": 0, "thought": "x"}  # illegal here
    assert lou.act(OBS["poker"]).kind == "call"

    delia = DeliberateLLMBrain()
    delia._gut = StubGut()
    answers = iter([{"game": "EV -1/6 per credit", "risk": "covers 19+ spins"},
                    {"kind": "bet", "amount": 4, "thought": "test"}])
    delia.llm.ask = lambda *a, **k: next(answers)
    a = delia.act(OBS["slots"])
    assert (a.kind, a.amount) == ("bet", 4) and delia.gut_overrides == 1, (a, delia.traces[-1])
    print(f"  stubbed Delia thought: {a.thought}")

    every = SingleLLMBrain(every=3)
    every.llm.ask = lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not call"))
    assert every.act(OBS["slots"]).amount == 3  # round 2 of 3: repeat last stake, no call
    print("stubbed: ok")


def live_checks():
    """At most 5 real calls: Lou once (1), Delia once (2), Lou on poker (1)."""
    lou, delia = SingleLLMBrain(), DeliberateLLMBrain()
    if not lou.llm.online:
        print("live: skipped (no ANTHROPIC_API_KEY)")
        return
    for brain, game in ((lou, "slots"), (delia, "slots"), (lou, "poker")):
        brain.reset(game, OBS[game].bankroll)
        a = brain.act(OBS[game])
        print(f"  live {brain.name:5} {game:6} -> {a.kind} {a.amount:g} | {a.thought}")
    assert client.SPEND["calls"] <= 5
    print(f"  delia reports: {delia.traces[-1]['reports']}")
    print(f"live: {client.SPEND['calls']} calls, ${client.SPEND['usd']:.4f}  lou={lou.llm.usage}  delia={delia.llm.usage}")


if __name__ == "__main__":
    offline_checks()
    stubbed_checks()
    if "--live" in sys.argv:
        live_checks()
