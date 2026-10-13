"""Data-free default policy, plus bet snapping shared by every house-game brain.

Used whenever a brain has no trained model for a game (missing checkpoint, missing data,
missing API key): bet the minimum, stop after a fixed number of rounds. In poker: check
when free, call small bets, otherwise fold.
"""
import math

from agents.brain import Action, Observation

MAX_ROUNDS = 30


def snap(amount: float, obs: Observation):
    """Closest legal, affordable bet to `amount`, or None if nothing is affordable.

    Reads obs.legal["bets"] (a list) if present, else obs.legal["min_bet"] / ["max_bet"].
    """
    bets = obs.legal.get("bets")
    if bets:
        ok = [b for b in bets if b <= obs.bankroll + 1e-9]
        return min(ok, key=lambda b: abs(b - amount)) if ok else None
    lo, hi = obs.legal.get("min_bet", 0), obs.legal.get("max_bet", math.inf)
    amount = min(max(amount, lo), hi, obs.bankroll)
    return amount if amount > 0 and amount >= lo else None


def min_bet(obs: Observation) -> float:
    bets = obs.legal.get("bets")
    return min(bets) if bets else obs.legal.get("min_bet", 1)


def poker_default(obs: Observation) -> Action:
    acts = obs.legal.get("actions", [])
    if "check" in acts:
        return Action("check", thought="default: check")
    if "call" in acts and obs.state.get("to_call", 0) <= 0.05 * obs.bankroll:
        return Action("call", thought="default: cheap call")
    return Action("fold", thought="default: fold")


def default_action(obs: Observation) -> Action:
    if obs.game == "poker":
        return poker_default(obs)
    if len(obs.history) >= MAX_ROUNDS:
        return Action("quit", thought="default: that's enough for now")
    bet = snap(min_bet(obs), obs)
    if bet is None:
        return Action("quit", thought="default: can't cover the minimum")
    return Action("bet", bet, "default: minimum bet")


class FallbackBrain:
    """Stand-in for a brain that could not load. Same key/name, trained = False."""

    def __init__(self, key: str, name: str):
        self.key, self.name, self.trained = key, name, False

    def reset(self, game: str, bankroll: float) -> None:
        pass

    def act(self, obs: Observation) -> Action:
        return default_action(obs)
