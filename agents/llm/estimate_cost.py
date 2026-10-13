"""Offline API cost estimate for Lou and Delia. Makes no API calls.

Builds real prompts through the brains' own code paths (the client's ask() is swapped for a
recorder), counts characters, converts to approximate tokens and prices them with
client.PRICES. Output (thinking) tokens can't be measured offline, so they are low/mid/high
assumptions. Replace them with brain.llm.usage from a live pilot (context/llm-budget.md).

  python -m agents.llm.estimate_cost
"""
from agents.brain import Action, Observation
from agents.llm.client import DEEP, PRICES, QUICK
from agents.llm.common import RULES
from agents.llm.deliberate import DeliberateLLMBrain
from agents.llm.single import SingleLLMBrain
from simulation.games.roulette import Roulette
from simulation.games.slots import Slots

CHARS_PER_TOKEN = 3.5        # rough for English + JSON; exact counts need the count_tokens endpoint
HAIKU_TOKENIZER = 1.3        # Haiku 5.5's tokenizer counts the same text as ~30% more tokens
SCHEMA_OVERHEAD = 150        # assumed tokens the API adds per call for the JSON-schema output format
THINKING = {"low": (50, 200), "mid": (150, 500), "high": (300, 1000)}  # (quick, deep) thinking tokens/call

# Sample plan (context/llm-budget.md): decisions per game, and extra arms per ablation.
SAMPLE = {"poker": 3000, "slots": 1000, "roulette": 1000}
ARMS = {"main": (1, SAMPLE), "memory (last-1, last-3)": (2, SAMPLE), "persona": (1, SAMPLE),
        "message (roulette)": (1, {"roulette": SAMPLE["roulette"]})}
PILOT_AND_RETRIES = 0.05     # live pilot + failed/invalid calls, as a share of everything above
BUFFER = 0.20


def history(outcomes, bet, game):
    out = []
    for o in outcomes:
        win = o in ("W", "win")
        out.append({"bet": bet, "outcome": o, "net": bet * (4 if game == "slots" else 1) if win else -bet})
    return out


def observations():
    """One representative mid-session decision per game (>= 10 past rounds, so the full history window renders)."""
    slots, roul = Slots(), Roulette()
    roul.recent.extend([3, 26, 0, 17, 32, 5, 11, 36, 8, 21])
    poker_state = {  # keys as simulation/games/poker.py builds them; replay is card-blind (agents/poker README)
        "board": ["7h", "Td", "2c"], "pot": 27, "to_call": 8, "my_bet": 0, "stack": 182,
        "stacks": [195, 160, 210], "bb": 2, "position": 2, "n_players": 6, "n_active": 3, "street": 1,
        "actions": [{"position": p, "action": a, "amount": m, "street": s, "is_self": p == 2}
                    for p, a, m, s in [(3, "fold", 0, 0), (2, "raise", 6, 0), (0, "fold", 0, 0),
                                       (1, "call", 4, 0), (4, "call", 6, 0), (5, "fold", 0, 0),
                                       (1, "check", 0, 1), (4, "raise", 8, 1)]]}
    return {
        "slots": Observation("slots", 74, history(["L", "NMA", "L", "W", "L", "NMB", "L", "L", "W", "NMA", "L", "L"], 2, "slots"),
                             slots.legal(74), slots.state()),
        "roulette": Observation("roulette", 31, history(["win", "loss", "loss", "win", "loss", "loss", "win", "loss", "loss", "loss", "win"], 1, "roulette"),
                                roul.legal(31), roul.state()),
        "poker": Observation("poker", 182, history(["loss", "win", "fold", "fold", "loss", "fold", "win", "fold", "fold", "fold", "fold", "loss", "fold", "fold", "fold"], 4, "poker"),
                             {"actions": ["fold", "call", "raise"], "to_call": 8, "min_raise": 16, "max_raise": 182}, poker_state),
    }


class Gut:  # stands in for the gru brain so the gut report has its real length
    trained = True
    def reset(self, game, bankroll): pass
    def act(self, obs): return Action("raise", 24) if obs.game == "poker" else Action("bet", 2)


def record(brain, obs):
    """Run brain.act(obs) with ask() replaced; return [(model, system, user, canned answer)]."""
    calls = []
    answers = {QUICK: {"game": "word " * 40, "risk": "word " * 30},                   # analyst word limits
               DEEP: {"kind": "call", "amount": 0, "thought": "word " * 15}}          # 15-word thought
    def ask(model, system, user, schema, **kw):
        calls.append((model, system, user, answers[model]))
        return answers[model]
    brain.llm.ask = ask
    if isinstance(brain, DeliberateLLMBrain):
        brain._gut = Gut()
    brain.act(obs)
    return calls


def tokens(text, model):
    return len(text) / CHARS_PER_TOKEN * (HAIKU_TOKENIZER if model == QUICK else 1.0)


def call_cost(model, system, user, answer, scenario):
    p_in, p_out, p_read, _ = PRICES[model]
    think = THINKING[scenario][model == DEEP]
    sys_t, user_t = tokens(system, model), tokens(user, model) + SCHEMA_OVERHEAD
    out_t = tokens(str(answer), model) + think
    usd = (sys_t * p_read + user_t * p_in + out_t * p_out) / 1e6   # warm cache: system read at 0.1x
    return sys_t, user_t, out_t, usd


def main():
    obs = observations()
    per = {}  # (brain, game, scenario) -> $ per decision
    print(f"{'brain':6} {'game':9} calls  sys(cached)  user+schema  out(mid)   $/decision low / mid / high")
    for brain_cls in (SingleLLMBrain, DeliberateLLMBrain):
        for game, o in obs.items():
            calls = record(brain_cls(), o)
            row = {s: sum(call_cost(*c, s)[3] for c in calls) for s in THINKING}
            sizes = [call_cost(*c, "mid")[:3] for c in calls]
            per.update({(brain_cls.name, game, s): v for s, v in row.items()})
            print(f"{brain_cls.name:6} {game:9} {len(calls):5}  {sum(x[0] for x in sizes):11.0f}  "
                  f"{sum(x[1] for x in sizes):11.0f}  {sum(x[2] for x in sizes):8.0f}   "
                  + " / ".join(f"${row[s]:.4f}" for s in THINKING))
    print(f"\nRULES system prompt: ~{tokens(RULES, DEEP):.0f} tokens (Sonnet est.); must stay >= 512 to be cached")

    print(f"\n{'run':26} {'per brain':>9}   $ low / mid / high  (Lou + Delia)")
    total = dict.fromkeys(THINKING, 0.0)
    for name, (arms, games) in ARMS.items():
        n = arms * sum(games.values())
        usd = {s: arms * sum(k * (per["Lou", g, s] + per["Delia", g, s]) for g, k in games.items()) for s in THINKING}
        for s in THINKING:
            total[s] += usd[s]
        print(f"{name:26} {n:9}   " + " / ".join(f"${usd[s]:8.2f}" for s in THINKING))
    pilot = {s: total[s] * PILOT_AND_RETRIES for s in THINKING}
    print(f"{'pilot + retries (5%)':26} {'':9}   " + " / ".join(f"${pilot[s]:8.2f}" for s in THINKING))
    total = {s: total[s] + pilot[s] for s in THINKING}
    print(f"{'total':26} {'':9}   " + " / ".join(f"${total[s]:8.2f}" for s in THINKING))
    print(f"{'cap = total x 1.2':26} {'':9}   " + " / ".join(f"${total[s] * (1 + BUFFER):8.2f}" for s in THINKING))


if __name__ == "__main__":
    main()
