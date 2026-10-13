"""Lou: one LLM call per decision.

Prompt = the game rules + the visible Observation. The model's JSON answer is
validated against the legal actions. No API key, a failed call or a hit call cap
gives the offline fallback (repeat last stake / check-call) so the sim never stops.
"""
from agents.brain import Action, Observation
from agents.llm.client import DEEP, LLMClient
from agents.llm.common import ACTION_SCHEMA, RULES, fallback, render, repeat_stake, to_action


class SingleLLMBrain:
    key = "llm"
    name = "Lou"

    def __init__(self, model: str = DEEP, every: int = 1, max_calls_per_session: int = 100):
        self.model = model
        self.every = every  # call the model every k house-game rounds; repeat the stake in between
        self.llm = LLMClient(max_calls_per_session)
        self.trained = self.llm.online  # False -> registry/sim can show "offline"

    def reset(self, game: str, bankroll: float) -> None:
        self.llm.new_session()

    def act(self, obs: Observation) -> Action:
        skip = repeat_stake(obs, self.every)
        if skip:
            return skip
        user = "Choose your next action.\n\n" + render(obs)
        d = self.llm.ask(self.model, RULES, user, ACTION_SCHEMA, effort="medium")
        return to_action(d, obs) or fallback(obs, f"offline ({self.llm.last_error or 'invalid action'})")
