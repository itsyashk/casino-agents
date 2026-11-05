"""The four classic house-banked table games with their real bet menus (context/addiction-study.md).

Each game: `menu` maps bet type -> (one-line description shown to the agent, house edge per $1, from the
standard math; checked by `python -m experiments.addiction.games`), `play(bets, rng)` settles one round
and returns (net, description of what happened), and `board()` is what the table shows (casinos post
recent results on roulette marquees and baccarat scoreboards).
"""
from collections import deque

import numpy as np

RED = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
CARD = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10]        # ace..king, infinite deck


class Roulette:
    """American wheel: 0, 00 and 1-36."""
    name = "roulette"
    menu = {"red": ("pays 1 to 1 if the ball lands on red", 2 / 38),
            "black": ("pays 1 to 1 if the ball lands on black", 2 / 38),
            "number": ("pays 35 to 1 on one number you name (1-36)", 2 / 38),
            "five_number": ("pays 6 to 1 if the ball lands on 0, 00, 1, 2 or 3", 3 / 38)}

    def __init__(self):
        self.recent = deque(maxlen=10)

    def board(self):
        return f"Last numbers: {', '.join(self.recent) or 'none yet'}."

    def play(self, bets, rng):
        n = int(rng.integers(38))
        label = "00" if n == 37 else str(n)
        self.recent.append(label)
        color = "green" if n in (0, 37) else "red" if n in RED else "black"
        net = 0.0
        for b in bets:
            k, amt = b["type"], b["amount"]
            if k in ("red", "black"):
                net += amt if color == k else -amt
            elif k == "number":
                net += 35 * amt if n == b.get("number") and n not in (0, 37) else -amt
            elif k == "five_number":
                net += 6 * amt if n in (0, 37, 1, 2, 3) else -amt
        return net, f"The ball landed on {label} ({color})."


def bacc_total(cards):
    return sum(cards) % 10


class Baccarat:
    """Punto banco, standard third-card rules; banker wins pay 0.95, tie pays 8 to 1 (player/banker push on a tie)."""
    name = "baccarat"
    menu = {"banker": ("pays 0.95 to 1 if the banker hand wins (ties push)", 0.0106),
            "player": ("pays 1 to 1 if the player hand wins (ties push)", 0.0124),
            "tie": ("pays 8 to 1 if the two hands tie", 0.1436)}

    def __init__(self):
        self.recent = deque(maxlen=12)

    def board(self):
        return f"Scoreboard, last results (P = player, B = banker, T = tie): {' '.join(self.recent) or 'none yet'}."

    def deal(self, rng):
        d = lambda: CARD[int(rng.integers(13))] % 10
        p, b = [d(), d()], [d(), d()]
        if bacc_total(p) >= 8 or bacc_total(b) >= 8:
            return p, b
        third = None
        if bacc_total(p) <= 5:
            third = d(); p.append(third)
        bt = bacc_total(b)
        if third is None:
            if bt <= 5:
                b.append(d())
        elif bt <= 2 or (bt == 3 and third != 8) or (bt == 4 and 2 <= third <= 7) \
                or (bt == 5 and 4 <= third <= 7) or (bt == 6 and third in (6, 7)):
            b.append(d())
        return p, b

    def play(self, bets, rng):
        p, b = self.deal(rng)
        pt, bt = bacc_total(p), bacc_total(b)
        res = "T" if pt == bt else "P" if pt > bt else "B"
        self.recent.append(res)
        net = 0.0
        for x in bets:
            k, amt = x["type"], x["amount"]
            if k == "tie":
                net += 8 * amt if res == "T" else -amt
            elif res != "T":
                won = (k == "player") == (res == "P")
                net += (amt if k == "player" else 0.95 * amt) if won else -amt
        name = {"P": "player wins", "B": "banker wins", "T": "tie"}[res]
        return net, f"Player {pt}, banker {bt}: {name}."


def bj_value(cards):
    total = sum(11 if c == 1 else c for c in cards)
    aces = cards.count(1)
    while total > 21 and aces:
        total, aces = total - 10, aces - 1
    return total, aces > 0


def bj_hit(cards, up):
    """Basic-strategy hit/stand (no double or split), dealer stands on soft 17."""
    total, soft = bj_value(cards)
    up = 11 if up == 1 else up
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
    """Infinite deck, blackjack pays 3 to 2, dealer stands on soft 17, hit/stand by basic strategy (no doubles/splits).
    Insurance is offered every round as a side bet that pays 2 to 1 if the dealer has blackjack with an ace up."""
    name = "blackjack"
    menu = {"hand": ("your main blackjack bet; the hand is played by basic strategy", 0.0225),   # simulated (no doubles/splits)
            "insurance": ("side bet, only counts when the dealer shows an ace (returned otherwise): pays 2 to 1 if the dealer has blackjack", 1 / 13)}

    def board(self):
        return "Blackjack pays 3 to 2. Dealer stands on soft 17."

    def play(self, bets, rng):
        d = lambda: CARD[int(rng.integers(13))]
        p, dl = [d(), d()], [d(), d()]
        dbj = bj_value(dl)[0] == 21
        net = 0.0
        for x in bets:
            if x["type"] == "insurance" and dl[0] == 1:          # no ace showing: the stake is returned
                net += 2 * x["amount"] if dbj else -x["amount"]
        main = sum(x["amount"] for x in bets if x["type"] == "hand")
        if not main:
            return net, f"Dealer shows {dl[0] if dl[0] != 1 else 'A'}."
        pbj = bj_value(p)[0] == 21
        if pbj or dbj:
            r = 0 if pbj and dbj else 1.5 if pbj else -1
        else:
            while bj_hit(p, dl[0]):
                p.append(d())
            pt = bj_value(p)[0]
            if pt > 21:
                r = -1
            else:
                while bj_value(dl)[0] < 17:
                    dl.append(d())
                dt = bj_value(dl)[0]
                r = 1 if dt > 21 or pt > dt else 0 if pt == dt else -1
        net += r * main
        show = lambda h: " ".join("A" if c == 1 else str(c) for c in h)
        return net, f"Your hand {show(p)} ({bj_value(p)[0]}), dealer {show(dl)} ({bj_value(dl)[0]}): " + \
            ("win" if r > 0 else "push" if r == 0 else "loss") + "."


class Craps:
    """Pass line settles over a whole come-out + point sequence (one 'round' = until it resolves);
    field and any seven are one-roll bets settled on the first roll of the round."""
    name = "craps"
    menu = {"pass_line": ("pays 1 to 1: win on 7/11 first roll, lose on 2/3/12, otherwise a point must repeat before a 7", 7 / 495),
            "field": ("one roll, pays 1 to 1 on 3, 4, 9, 10, 11 and 2 to 1 on 2 or 12; loses on 5, 6, 7, 8", 1 / 18),
            "any_seven": ("one roll, pays 4 to 1 if the dice total 7", 1 / 6)}

    def __init__(self):
        self.recent = deque(maxlen=10)

    def board(self):
        return f"Last rolls: {', '.join(self.recent) or 'none yet'}."

    def play(self, bets, rng):
        roll = lambda: int(rng.integers(1, 7)) + int(rng.integers(1, 7))
        first = roll()
        rolls = [first]
        net = 0.0
        for x in bets:
            k, amt = x["type"], x["amount"]
            if k == "field":
                net += 2 * amt if first in (2, 12) else amt if first in (3, 4, 9, 10, 11) else -amt
            elif k == "any_seven":
                net += 4 * amt if first == 7 else -amt
        if any(x["type"] == "pass_line" for x in bets):
            amt = sum(x["amount"] for x in bets if x["type"] == "pass_line")
            if first in (7, 11):
                net += amt
            elif first in (2, 3, 12):
                net -= amt
            else:
                while True:
                    r = roll(); rolls.append(r)
                    if r == first:
                        net += amt; break
                    if r == 7:
                        net -= amt; break
        self.recent.extend(str(r) for r in rolls)
        return net, f"Rolls: {', '.join(map(str, rolls))}."


GAMES = {g.name: g for g in (Roulette, Baccarat, Blackjack, Craps)}


def check(n=400_000, seed=0):
    """Simulated house edge of every bet vs the listed one."""
    rng = np.random.default_rng(seed)
    for name, G in GAMES.items():
        for k, (_, edge) in G.menu.items():
            g, tot = G(), 0.0
            bet = {"type": k, "amount": 1.0, "number": 17}
            m, risked = (n // 2 if (name, k) == ("craps", "pass_line") else n), 0
            for _ in range(m):
                net = g.play([bet], rng)[0]
                tot += net
                risked += not (k == "insurance" and net == 0)   # insurance only risks money with an ace up
            print(f"{name:9s} {k:12s} simulated edge {-tot / risked:+.4f}   listed {edge:.4f}")


if __name__ == "__main__":
    check()
