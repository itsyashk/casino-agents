"""Slots: Palmer-style 3-reel machine. Bets 1-5 credits.

Outcomes: L (loss) 1/2, W (win) 1/6, NMA / NMB (near-miss types A and B, both losses) 1/6 each.
A win pays 5x the bet, stake included (net +4x). Change PAYOUT if the data says otherwise.
"""

BETS = [1, 2, 3, 4, 5]
PAYOUT = 5
OUTCOMES = ["L", "L", "L", "W", "NMA", "NMB"]   # uniform draw gives 1/2, 1/6, 1/6, 1/6


class Slots:
    name = "slots"
    seats = 4

    def legal(self, bankroll):
        bets = [b for b in BETS if b <= bankroll]
        return {"bets": bets, "min_bet": BETS[0], "max_bet": bets[-1] if bets else 0}

    def state(self):
        return {"payout": PAYOUT}

    def play(self, bet, rng):
        outcome = rng.choice(OUTCOMES)
        net = bet * (PAYOUT - 1) if outcome == "W" else -bet
        return {"outcome": outcome, "net": net}
