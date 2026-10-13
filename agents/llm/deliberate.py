"""Delia: TradingAgents-style structured deliberation (arXiv 2412.20138, adapted).

Per decision, four analysts write short reports into one shared state:
  game   - odds / expected value of each legal action        (quick-tier LLM)
  risk   - bankroll check                                    (quick-tier LLM, same call)
  gut    - what the data-calibrated imitation model ("gru") would do here (no LLM)
  memory - last outcome, streak, cumulative P/L               (no LLM)
Then a deep-tier decision maker reads the reports + observation and picks the Action.
We count how often the decision overrides the gut model (secondary RQ1).
"""
from agents.brain import Action, Observation
from agents.llm.client import DEEP, QUICK, LLMClient
from agents.llm.common import ACTION_SCHEMA, RULES, fallback, render, repeat_stake, to_action

ANALYST_SCHEMA = {
    "type": "object",
    "properties": {"game": {"type": "string"}, "risk": {"type": "string"}},
    "required": ["game", "risk"],
    "additionalProperties": False,
}

ANALYST_TASK = """Act as two analysts writing short factual reports for a decision maker. Do not choose the action.
- game: the win probability, payout and expected value per credit of each legal action right now (poker: hand strength, pot odds). At most 40 words.
- risk: how the bankroll compares with the legal stakes (how many rounds it covers, how close to running out). At most 30 words."""

DECIDER_TASK = """Analyst reports for this decision are below, followed by the situation. The gut report is a model fit to recorded choices of real players in this game. Weigh the reports and choose your next action."""


def memory_report(obs: Observation) -> str:
    h = obs.history
    if not h:
        return "first round of the session"
    nets = [r.get("net", 0) for r in h]
    sign = (nets[-1] > 0) - (nets[-1] < 0)
    streak = 0
    for n in reversed(nets):
        if (n > 0) - (n < 0) != sign:
            break
        streak += 1
    word = {1: "win", -1: "loss", 0: "push"}[sign] + ("" if streak == 1 else {1: "s", -1: "es", 0: "es"}[sign])
    return f"{streak} {word} in a row, net {sum(nets):+g}; last {h[-1].get('outcome', '?')} (net {nets[-1]:+g}) of {len(h)} rounds"


def _short(a: Action) -> str:
    return f"{a.kind} {a.amount:g}" if a.kind in ("bet", "raise") else a.kind


class DeliberateLLMBrain:
    key = "llm_deliberate"
    name = "Delia"

    def __init__(self, every: int = 1, max_calls_per_session: int = 200):
        self.every = every  # deliberate every k house-game rounds; repeat the stake in between
        self.llm = LLMClient(max_calls_per_session)
        self.trained = self.llm.online
        self._gut = None          # lazily loaded "gru" brain; False once it failed to load
        self.traces: list[dict] = []   # full per-decision deliberation, for logging
        self.gut_checks = 0
        self.gut_overrides = 0

    @property
    def override_rate(self) -> float:
        return self.gut_overrides / self.gut_checks if self.gut_checks else 0.0

    def reset(self, game: str, bankroll: float) -> None:
        self.llm.new_session()
        gut = self._load_gut()
        if gut:
            try:
                gut.reset(game, bankroll)
            except Exception:
                self._gut = False

    def _load_gut(self):
        if self._gut is None:
            try:
                from agents.registry import load_brain
                self._gut = load_brain("gru")
            except Exception:
                self._gut = False
        return self._gut

    def _gut_action(self, obs: Observation) -> Action | None:
        gut = self._load_gut()
        if not gut:
            return None
        try:
            return gut.act(obs)
        except Exception:
            return None

    def act(self, obs: Observation) -> Action:
        skip = repeat_stake(obs, self.every)
        if skip:
            return skip
        seen = render(obs)

        gut = self._gut_action(obs)
        if gut is None:
            gut_txt = "unavailable"
        else:
            trained = getattr(self._gut, "trained", True)
            gut_txt = f"{_short(gut)}" + ("" if trained else " (untrained default policy, not fit to data)")
        analysts = self.llm.ask(QUICK, RULES, ANALYST_TASK + "\n\n" + seen, ANALYST_SCHEMA, effort="low") or {}
        reports = {
            "game": analysts.get("game", "unavailable"),
            "gut": gut_txt,
            "memory": memory_report(obs),
            "risk": analysts.get("risk", "unavailable"),
        }

        user = DECIDER_TASK + "\n\n" + "\n".join(f"[{k} analyst] {v}" for k, v in reports.items()) + "\n\n" + seen
        d = self.llm.ask(DEEP, RULES, user, ACTION_SCHEMA, effort="medium")
        reason = str((d or {}).get("thought", ""))[:60]
        thought = f"gut:{_short(gut) if gut else '-'} | {reports['memory'].split(';')[0]} => {reason}"
        action = to_action(d, obs, thought) or fallback(obs, f"offline ({self.llm.last_error or 'invalid action'})")

        override = None
        if gut is not None and not action.thought.startswith("offline"):
            override = _short(action) != _short(gut)
            self.gut_checks += 1
            self.gut_overrides += override
        self.traces.append({"game": obs.game, "round": len(obs.history), "reports": reports,
                            "decision": d, "action": _short(action), "gut_overridden": override})
        return action
