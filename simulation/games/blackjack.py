"""Blackjack: the brain picks the bet; hit/stand follows basic strategy (no public human hit/stand data).

Infinite deck, dealer stands on soft 17, blackjack pays 3:2, no doubles or splits.
"""
TABLE_MAX = 100
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]


def value(cards):
    """(total, soft) for a hand; soft means an ace still counts as 11."""
    total = sum({"A": 11, "J": 10, "Q": 10, "K": 10}.get(c) or int(c) for c in cards)
    aces = cards.count("A")
    while total > 21 and aces:
        total, aces = total - 10, aces - 1
    return total, aces > 0


def should_hit(cards, dealer_up):
    total, soft = value(cards)
    up = value([dealer_up])[0]                 # 2..11
    if soft:
        return total <= 17 or (total == 18 and up >= 9)
    if total >= 17:
        return False
    if total >= 13:
        return up >= 7
    if total == 12:
        return not 4 <= up <= 6
    return True


class Blackjack:
    name = "blackjack"
    seats = 5

    def legal(self, bankroll):
        return {"min_bet": 1, "max_bet": int(min(TABLE_MAX, bankroll))}

    def state(self):
        return {"rules": "S17, 3:2, basic-strategy hit/stand"}

    def play(self, bet, rng):
        draw = lambda: rng.choice(RANKS)
        player, dealer = [draw(), draw()], [draw(), draw()]
        p, d = value(player)[0], value(dealer)[0]
        if p == 21 or d == 21:
            outcome = "push" if p == d else "win" if p == 21 else "loss"
            net = 1.5 * bet if outcome == "win" else (0 if outcome == "push" else -bet)
            return {"outcome": outcome, "net": net, "player": player, "dealer": dealer}
        while should_hit(player, dealer[0]):
            player.append(draw())
        p = value(player)[0]
        if p <= 21:
            while value(dealer)[0] < 17:
                dealer.append(draw())
        d = value(dealer)[0]
        if p > 21 or (d <= 21 and d > p):
            outcome, net = "loss", -bet
        elif d > 21 or p > d:
            outcome, net = "win", bet
        else:
            outcome, net = "push", 0
        return {"outcome": outcome, "net": net, "player": player, "dealer": dealer}
