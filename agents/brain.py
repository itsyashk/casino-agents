"""The one contract between agent brains and the simulation.

The simulation builds an Observation (only what the player could see at that moment),
asks a Brain for an Action, then resolves the round itself. Brains never touch game
internals, future outcomes or other players' hidden cards.
"""
from dataclasses import dataclass, field
from typing import Protocol

GAMES = ("slots", "roulette", "blackjack", "poker")


@dataclass
class Observation:
    game: str                                   # one of GAMES
    bankroll: float                             # credits the player holds right now
    history: list[dict] = field(default_factory=list)
    # Past rounds this session, oldest first. Each round: {"bet": float, "outcome": str, "net": float}
    # outcome examples: slots "L"/"W"/"NMA"/"NMB", roulette "win"/"loss", blackjack "win"/"loss"/"push".
    legal: dict = field(default_factory=dict)   # e.g. {"bets": [1, 2, 3, 4, 5]} or {"actions": ["fold", "call", "raise"], "min_raise": 4}
    state: dict = field(default_factory=dict)   # game-specific visible state (poker: hole cards, board, pot, to_call, position)


@dataclass
class Action:
    kind: str                # "bet" | "quit" (house games); "fold" | "check" | "call" | "raise" (poker)
    amount: float = 0.0      # bet size / raise-to amount; 0 for quit, fold, check, call
    thought: str = ""        # optional one-liner the simulation shows in a speech bubble


class Brain(Protocol):
    key: str                 # registry key, e.g. "gru"
    name: str                # display name, e.g. "Gus"

    def reset(self, game: str, bankroll: float) -> None:
        """Start a new session."""

    def act(self, obs: Observation) -> Action:
        """Choose the next action from what is visible now."""
