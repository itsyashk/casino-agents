"""Roulette: European single-zero wheel. The brain picks the stake; it always goes on red (even money).

Zero and black lose. The last numbers are public (they are on the table's marquee), so they go in the state.
"""
from collections import deque

RED = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
TABLE_MAX = 100


class Roulette:
    name = "roulette"
    seats = 4

    def __init__(self):
        self.recent = deque(maxlen=10)

    def legal(self, bankroll):
        return {"min_bet": 1, "max_bet": int(min(TABLE_MAX, bankroll))}

    def state(self):
        return {"bet_on": "red", "payout": 1, "recent_numbers": list(self.recent)}

    def play(self, bet, rng):
        number = rng.randrange(37)
        self.recent.append(number)
        won = number in RED
        return {"outcome": "win" if won else "loss", "net": bet if won else -bet, "number": number}
