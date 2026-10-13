"""Poker: 6-max no-limit hold'em, one hand at a time, run by pokerkit.

Each brain sees its own hole cards, the board, pot, stacks, bets and the public actions so far,
never other players' hole cards. Seats follow pokerkit (the last seat is the button); obs.state uses
the poker brain's keys and position codes (0 SB, 1 BB, 2 BTN, 3 CO, ...).
Blinds 1/2, each player sits with min(bankroll, BUY_IN_CAP).
"""
from pokerkit import Automation as A, Mode, NoLimitTexasHoldem

from agents.brain import Observation
from agents.poker.preprocess import pos_code

SEATS = 6
BLINDS = (1, 2)
BUY_IN_CAP = 200
STREETS = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}   # by board size
STREET_NO = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}
AUTO = (A.ANTE_POSTING, A.BET_COLLECTION, A.BLIND_OR_STRADDLE_POSTING, A.CARD_BURNING, A.HOLE_DEALING,
        A.BOARD_DEALING, A.HOLE_CARDS_SHOWING_OR_MUCKING, A.HAND_KILLING, A.CHIPS_PUSHING, A.CHIPS_PULLING)


def cards(cs):
    return [repr(c) for c in cs]


def legal(s):
    to_call = s.checking_or_calling_amount or 0
    acts = (["fold"] if to_call > 0 else []) + ["call" if to_call else "check"]
    out = {"actions": acts, "to_call": to_call}
    if s.can_complete_bet_or_raise_to():
        acts.append("raise")
        out["min_raise"] = s.min_completion_betting_or_raising_to_amount
        out["max_raise"] = s.max_completion_betting_or_raising_to_amount
    return out


def play_hand(players, decide):
    """players: patrons in seat order, last one is the button. decide(patron, obs) -> Action.

    Returns (actions, results): actions = public per-decision dicts, results = per-player dicts.
    """
    n = len(players)
    # heads-up pokerkit seats seat 0 as BB and seat 1 (button) as SB; the training data has p1 = SB
    pos = [1, 0] if n == 2 else [pos_code(i, n) for i in range(n)]
    start = [int(min(p.bankroll, BUY_IN_CAP)) for p in players]
    s = NoLimitTexasHoldem.create_state(AUTO, True, 0, BLINDS, BLINDS[1], start, n, mode=Mode.CASH_GAME)
    low = list(s.stacks)                       # lowest stack seen = how much each player committed
    actions, quitters, vpip = [], set(), set()
    while s.status and s.actor_index is not None and len(actions) < 200:
        i = s.actor_index
        board = cards(c[0] for c in s.board_cards)
        lg = legal(s)
        street = STREETS[len(board)]
        obs = Observation(
            game="poker", bankroll=players[i].bankroll, history=list(players[i].session), legal=lg,
            # keys follow agents/poker/brain.py (position code 0 SB, 1 BB, 2 BTN, 3 CO..., street 0-3)
            state={"hole_cards": cards(s.hole_cards[i]), "board": board, "pot": s.total_pot_amount,
                   "to_call": lg["to_call"], "my_bet": s.bets[i], "stack": s.stacks[i],
                   "stacks": [s.stacks[j] for j in range(n) if j != i and s.statuses[j]],
                   "bb": BLINDS[1], "position": pos[i], "n_players": n, "n_active": sum(s.statuses),
                   "street": STREET_NO[street],
                   "actions": [{"position": pos[a["seat"]], "action": a["kind"], "amount": a["amount"],
                                "street": STREET_NO[a["street"]], "is_self": a["seat"] == i} for a in actions]})
        act = decide(players[i], obs)
        kind = act.kind
        if kind == "quit":
            quitters.add(i)
            kind = "fold"
        if kind == "fold" and lg["to_call"] == 0:
            kind = "check"
        if kind == "raise" and "raise" in lg["actions"]:
            amount = int(min(max(act.amount, lg["min_raise"]), lg["max_raise"]))
            s.complete_bet_or_raise_to(amount)
        elif kind == "fold":
            amount = 0
            s.fold()
        else:
            kind, amount = ("call" if lg["to_call"] else "check"), lg["to_call"]
            s.check_or_call()
        if street == "preflop" and kind in ("call", "raise") and amount:
            vpip.add(i)                        # voluntarily put chips in preflop (blinds don't count)
        low = [min(a, b) for a, b in zip(low, s.stacks)]
        actions.append({"seat": i, "agent": players[i].key, "kind": kind, "amount": amount,
                        "thought": act.thought, "street": street,
                        "board": cards(c[0] for c in s.board_cards), "pot": s.total_pot_amount})
    results = []
    for i, p in enumerate(players):
        net = s.payoffs[i] if not s.status else 0
        outcome = "win" if net > 0 else "loss" if net < 0 else "push"
        results.append({"agent": p.key, "bet": start[i] - low[i], "net": net, "outcome": outcome,
                        "quit": i in quitters, "vpip": i in vpip, "hole": cards(s.hole_cards[i])})
    return actions, results
