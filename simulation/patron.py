"""A patron: one agent's wallet, current session, stats, and a crash-proof call to its brain."""
import logging
from collections import deque

from .brains import DESIGNS, StubBrain

log = logging.getLogger("simulation")
START_BANKROLL = 500        # Palmer slots endowment, used for every game


class Patron:
    def __init__(self, key, name, sprite, brain):
        self.key, self.name, self.sprite, self.brain = key, name, sprite, brain
        self.design = DESIGNS.get(key, key)
        self.stub = StubBrain(key, name)          # used if the real brain throws
        self.bankroll = float(START_BANKROLL)
        self.game, self.seat = None, None
        self.session = []                         # this session's rounds: {"bet", "outcome", "net"} (+ poker "vpip")
        self.decisions = deque(maxlen=10)         # for the inspect panel
        self.away = 0                             # steps until the next visit
        self.errors = 0
        self.stats = {"rounds": 0, "wagered": 0.0, "net": 0.0, "quits": 0, "busts": 0, "caps": 0,
                      "sessions": 0, "rebuys": 0, "brain_errors": 0, "by_game": {}}

    def decide(self, obs):
        try:
            act = self.brain.act(obs)
            if not getattr(act, "kind", None):
                raise ValueError(f"bad action {act!r}")
            return act
        except Exception as e:
            self.stats["brain_errors"] += 1
            if self.stats["brain_errors"] <= 3:
                log.warning("%s brain.act failed on %s (%s): stub action used", self.key, obs.game, e)
            return self.stub.act(obs)

    def record(self, game, bet, outcome, net, kind, thought, **extra):
        self.session.append({"bet": bet, "outcome": outcome, "net": net, **extra})   # poker adds "vpip"
        self.bankroll += net
        s = self.stats
        g = s["by_game"].setdefault(game, {"rounds": 0, "wagered": 0.0, "net": 0.0})
        for d in (s, g):
            d["rounds"] += 1
            d["wagered"] += bet
            d["net"] += net
        self.decisions.append({"game": game, "kind": kind, "bet": bet, "outcome": outcome, "net": net,
                               "thought": thought})

    @property
    def trained(self):
        return bool(getattr(self.brain, "trained", False))   # read live: LLM brains can go offline

    @property
    def tilt(self):
        """Display-only label: lost the last 3 rounds in a row."""
        return len(self.session) >= 3 and all(r["net"] < 0 for r in self.session[-3:])
