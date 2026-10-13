"""ModelBrain: a brain driven by trained imitation models (Ledger = baseline, Gus = GRU, Ace = transformer).

Per game it loads checkpoints/<game>/<model>.pt and samples the next action from the model's
predicted distribution over what a human would do, given only the visible history:
  slots     - bet 1-5 credits from the Palmer model; stops after 60 spins (Palmer sessions are fixed length)
  roulette  - stake (1-20 chips, 1 chip = starting bankroll / 50, capped so 20 chips fit the table max) or quit,
              from the Newall model
  blackjack - at session start the Banerjee session model picks a per-hand stake and a session
              length from the brain's own previous sessions; it bets that stake until it stops
  poker     - delegated to agents.poker.brain.PokerPolicy
Games without a checkpoint use the data-free default policy (agents/fallback.py).
Money units: slots and blackjack bets are taken as credits = data units (credits, EUR).
"""
import numpy as np
import torch

from agents import features as F
from agents import models
from agents.brain import Action, Observation
from agents.fallback import default_action, poker_default, snap

SLOT_SPINS = 60
ROULETTE_START_CHIPS = 50   # Newall 2023: GBP 5.00 start = 50 chips of GBP 0.10
OUTCOME_WORDS = {"L": "a loss", "W": "a win", "NMA": "a near-miss", "NMB": "a near-miss"}


class ModelBrain:
    def __init__(self, key: str, name: str, candidates: list[str], seed=None):
        """candidates: model names to try per game; the one with the lowest validation NLL is used."""
        self.key, self.name = key, name
        self.rng = np.random.default_rng(seed)
        self.models = {}
        for game in ("slots", "roulette", "blackjack"):
            found = [m for c in candidates if (m := models.load(game, c))]
            if found:
                self.models[game] = min(found, key=lambda m: m[1]["metrics"]["val"]["nll"])
        self.trained = bool(self.models)
        self.sessions = []        # this brain's own past blackjack sessions (its memory across visits)
        self._poker = None
        self.game, self.start, self.last_history, self.plan, self.cache = None, 0.0, [], {}, ([], [])
        self.last_bank, self.pending, self.chip = 0.0, 0.0, None

    # --- Brain protocol
    def reset(self, game: str, bankroll: float) -> None:
        if self.game == "blackjack":
            self._remember_session(bankroll)
        self.game, self.start, self.last_history, self.plan, self.cache = game, bankroll, [], {}, ([], [])
        self.last_bank, self.pending, self.chip = bankroll, 0.0, None
        if game == "poker" and self._poker_policy() and hasattr(self._poker, "reset"):
            self._poker.reset(game, bankroll)

    def act(self, obs: Observation) -> Action:
        self.last_history, self.last_bank = obs.history, obs.bankroll
        if obs.game == "poker":
            return self._poker_act(obs)
        if obs.game not in self.models:
            a = default_action(obs)
        else:
            a = getattr(self, "_" + obs.game)(obs)
        self.pending = a.amount if a.kind == "bet" else 0.0
        return a

    def _remember_session(self, bankroll):
        """Store the blackjack visit that just ended. The last hand is never shown back in an Observation
        when the table ends the session (bust, cap), so it is rebuilt from the bankroll change."""
        h = list(self.last_history)
        if self.pending:
            net = bankroll - self.last_bank
            if min(abs(net - k * self.pending) for k in (-1, 0, 1, 1.5)) > 1e-6:   # rebuy in between: it was a loss
                net = -self.pending
            h.append({"bet": self.pending, "net": net})
        if h:
            self.sessions.append({"stake": sum(r["bet"] for r in h), "rounds": len(h), "net": sum(r["net"] for r in h),
                                  "gap_hr": self.plan.get("gap_hr") if self.sessions else None})   # data: no gap before visit 1

    # --- helpers
    @torch.no_grad()
    def _probs(self, game, encode, n_done):
        """Next-decision probabilities. Features for steps 0..n_done are cached and extended."""
        xs, ss = self.cache
        while len(xs) <= n_done:
            x, s = encode(len(xs))
            xs.append(x); ss.append(s)
        model, ck = self.models[game]
        logits = model(torch.tensor([xs]), torch.tensor([ss]))[0, -1]
        return [torch.softmax(lg, -1).numpy() for lg in models.split_heads(logits, ck["task"]["heads"])]

    def _sample(self, p):
        return int(self.rng.choice(len(p), p=p / p.sum()))

    def _slots(self, obs):
        h = obs.history
        if len(h) >= SLOT_SPINS:
            return Action("quit", thought=f"{SLOT_SPINS} spins done")
        p = self._probs("slots", lambda t: F.slots(h[:t]), len(h))[0]
        c = self._sample(p)
        bet = snap(c + 1, obs)
        if bet is None:
            return Action("quit", thought="out of credits")
        ctx = f"after {OUTCOME_WORDS[h[-1]['outcome']]}" if h else "first spin"
        return Action("bet", bet, f"{ctx}: bet {bet:g} (p={p[c]:.2f})")

    def _roulette(self, obs):
        if self.chip is None:   # fixed per session; 20 chips must fit under the table max
            self.chip = min(self.start / ROULETTE_START_CHIPS, obs.legal.get("max_bet", np.inf) / F.ROULETTE_CHIPS)
        h, chip = obs.history, self.chip

        def encode(t):
            bank = obs.bankroll if t == len(h) else self.start + sum(r["net"] for r in h[:t])
            return F.roulette(h[:t], bank, self.start, chip)

        p = self._probs("roulette", encode, len(h))[0]
        p = p * (np.arange(len(p)) * chip <= obs.bankroll + 1e-9)   # only affordable stakes (quit is always allowed)
        c = self._sample(p)
        bet = snap(c * chip, obs) if c != F.QUIT else None
        cum = obs.bankroll - self.start
        mood = f"{'up' if cum >= 0 else 'down'} {abs(cum):g}"
        if bet is None:
            return Action("quit", thought=f"walking away {mood}")
        last = f", last spin {'won' if h[-1]['net'] > 0 else 'lost'}" if h else ""
        return Action("bet", bet, f"{mood}{last}: stake {bet:g}")

    def _blackjack(self, obs):
        if not self.plan:
            gap, stake, rounds = self._probs("blackjack", lambda t: F.session(self.sessions[:t]), len(self.sessions))
            meta = self.models["blackjack"][1]["meta"]
            self.plan = {"stake": round(meta["stake_values"][self._sample(stake)], 1),
                         "rounds": max(1, int(round(meta["rounds_values"][self._sample(rounds)]))),
                         "gap_hr": meta["gap_values"][self._sample(gap)]}
        n = len(obs.history)
        if n >= self.plan["rounds"]:
            return Action("quit", thought=f"done after {n} hands")
        bet = snap(self.plan["stake"], obs)
        if bet is None:
            return Action("quit", thought="can't cover my usual stake")
        if n == 0:
            last = self.sessions[-1]["net"] if self.sessions else None
            why = "first visit" if last is None else f"last session {'won' if last > 0 else 'lost' if last < 0 else 'broke even'}"
            return Action("bet", bet, f"{why}: plan {bet:g}/hand for ~{self.plan['rounds']} hands")
        return Action("bet", bet, f"hand {n + 1}/{self.plan['rounds']}: bet {bet:g}")

    def _poker_policy(self):
        if self._poker is None:
            try:
                from agents.poker.brain import PokerPolicy
                self._poker = PokerPolicy(seed=int(self.rng.integers(2**31)))   # seeded runs stay reproducible
            except Exception:
                self._poker = False
        return self._poker

    def _poker_act(self, obs):
        if self._poker_policy():
            try:
                return self._poker.act(obs)
            except Exception:
                pass
        return poker_default(obs)
