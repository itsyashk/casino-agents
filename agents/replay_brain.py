"""Echo: replays the recorded bets of one held-out (test-split) human, as a reference player.

slots    - a Palmer test player's 60 bets, then stops
roulette - a Newall control test player's stakes (scaled to the sim bankroll), then stops where they stopped
Echo does not react to the simulation's outcomes: it is the human's tape, not a model.
Blackjack and poker have no round-level human data, so Echo uses the default policy there.
"""
import numpy as np

from agents.brain import Action, Observation
from agents.fallback import default_action, snap
from agents.paths import DATA


class ReplayBrain:
    key, name = "human_replay", "Echo"

    def __init__(self, seed=None):
        self.rng = np.random.default_rng(seed)
        self.pools = {}
        self.trained = (DATA / "slots/palmer-2024-near-miss/Study 3 Data.csv").exists() or \
                       (DATA / "roulette/newall-2023-take-time-to-think/participants_conditions.csv").exists()
        self.script, self.who = None, ""

    def _pool(self, game):
        if game not in self.pools:
            try:
                from agents.data import load_task
                self.pools[game] = [p for p in load_task(game)["players"] if p["split"] == "test" and p["rounds"]]
            except Exception:
                self.pools[game] = []
        return self.pools[game]

    def reset(self, game: str, bankroll: float) -> None:
        self.script = None
        pool = self._pool(game) if game in ("slots", "roulette") else []
        if pool:
            p = pool[self.rng.integers(len(pool))]
            scale = bankroll / p["start"] if game == "roulette" else 1.0
            self.script, self.who = [r["bet"] * scale for r in p["rounds"]], str(p["pid"])

    def act(self, obs: Observation) -> Action:
        if self.script is None:
            return default_action(obs)
        t = len(obs.history)
        if t >= len(self.script):
            return Action("quit", thought=f"player {self.who} stopped after {t} rounds")
        bet = snap(self.script[t], obs)
        if bet is None:
            return Action("quit", thought=f"player {self.who}'s next bet is more than I have")
        return Action("bet", bet, f"replaying player {self.who}: round {t + 1}, bet {bet:g}")
