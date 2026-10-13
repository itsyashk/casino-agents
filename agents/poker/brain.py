"""PokerPolicy: turns a poker Observation into an Action using the trained PokerNet.

House brains call PokerPolicy().act(obs) when obs.game == "poker". Without checkpoints/poker/best.pt
it falls back to a simple data-free rule policy (self.trained = False).

The model is card-blind (the data only shows hole cards for hands that reached showdown, which
leaks the future), so own-hand strength is added afterwards by one re-weighting step (STRENGTH_BETA).
STRENGTH_BETA is fit on Pluribus human decisions (all hole cards known): agents/poker/fit_strength.py.

obs.state keys read (all optional):
  hole_cards ["Ah","Kd"], board [...], pot, to_call, my_bet (already in this street), stack,
  stacks (other active players' stacks), bb (big blind in chips), bb_usd (big blind in $; default 1.0 =
  a $1 BB, mid of the 25NL-1000NL training range), position (0 SB, 1 BB, 2 BTN, 3 CO, ...
  or "SB"/"BB"/"BTN"/"CO"/"HJ"/"LJ"/"UTG"), n_players, n_active, street (0-3; default from board),
  actions: earlier actions this hand [{"position", "action" (fold/check/call/raise/allin or a
  preprocess.ACTIONS name), "street", "is_self"}]
obs.legal: {"actions": [...], "min_raise": x, "max_raise": y}   (raise amounts are raise-TO)
obs.history: this session's earlier hands, each {"net": chips won/lost, "vpip": bool (optional)}
"""
import math
import os
import random

from agents.brain import Action
from agents.poker.preprocess import ACTIONS, HIST_LEN, NO_CARD, RAISE_FRACS, BIG_LOSS_BB, card, slog

CKPT = os.path.join(os.path.dirname(__file__), "..", "..", "checkpoints", "poker", "best.pt")
STRENGTH_BETA = 2.5  # fold <-> raise shift by own-hand strength; fit in outputs/poker/strength_fit.json
POS_NAMES = {"SB": 0, "BB": 1, "BTN": 2, "CO": 3, "HJ": 4, "LJ": 5, "UTG": 6}
RAISES = range(3, 10)


def hand_strength(hole, board):
    """Rough 0..1 strength of own cards. Preflop: pairs/high/suited; postflop: made-hand category."""
    rank = lambda c: "23456789TJQKA".index(c[0]) + 2
    if len(hole) < 2:
        return 0.5
    if not board:
        hi, lo = sorted((rank(hole[0]), rank(hole[1])), reverse=True)
        s = 0.2 + 0.35 * (hi - 2) / 12 + 0.1 * (lo - 2) / 12
        s += 0.3 + 0.1 * (hi - 2) / 12 if hi == lo else 0.05 * (hole[0][1] == hole[1][1]) + 0.04 * (hi - lo == 1)
        return min(1.0, s)
    cs = hole + board
    counts = sorted([sum(rank(c) == r for c in cs) for r in {rank(c) for c in cs}], reverse=True)
    ranks = {rank(c) for c in cs} | ({1} if any(rank(c) == 14 for c in cs) else set())
    straight = any(all(r + i in ranks for i in range(5)) for r in range(1, 11))
    flush = max(sum(c[1] == s for c in cs) for s in "cdhs") >= 5
    cat = (7 if counts[0] == 4 else 6 if counts[0] == 3 and len(counts) > 1 and counts[1] >= 2 else 5 if flush
           else 4 if straight else 3 if counts[0] == 3 else 2 if counts[:2] == [2, 2] else 1 if counts[0] == 2 else 0)
    return [0.15, 0.45, 0.65, 0.72, 0.8, 0.85, 0.93, 0.98][cat]


class PokerPolicy:
    def __init__(self, checkpoint=CKPT, seed=None):
        self.rng = random.Random(seed)
        self.model, self.trained = None, False
        try:
            import torch
            from agents.poker.model import PokerNet
            ck = torch.load(checkpoint, map_location="cpu", weights_only=True)
            self.model = PokerNet(**ck["config"]).eval()
            self.model.load_state_dict(ck["model"])
            self.trained = True
        except Exception:  # missing checkpoint/torch: rule policy
            self.model = None

    def reset(self, game="poker", bankroll=0.0):
        pass

    def act(self, obs):
        st, legal = obs.state, obs.legal or {}
        names = legal.get("actions", ["fold", "check", "call", "raise"])
        to_call = float(st.get("to_call", 0))
        mask = [("fold" in names and to_call > 0), "check" in names, "call" in names] + ["raise" in names] * 6 \
            + ["raise" in names or "allin" in names]
        if not any(mask):
            return Action("fold")
        probs = self._model_probs(obs, mask) if self.model else self._rule_probs(to_call, mask)
        s = hand_strength(st.get("hole_cards", []), st.get("board", []))
        w = math.exp(STRENGTH_BETA * (s - 0.5) * 2)
        probs = [p / w if i == 0 else p * w if i in RAISES else p for i, p in enumerate(probs)]
        probs = [p if m else 0.0 for p, m in zip(probs, mask)]
        c = self.rng.choices(range(len(ACTIONS)), weights=probs)[0]
        return self._to_action(c, st, legal, to_call, probs[c] / sum(probs))

    def _rule_probs(self, to_call, mask):
        base = [0.0, 0.7, 0.0, 0, 0, 0.3, 0, 0, 0, 0.02] if to_call <= 0 else [0.5, 0, 0.3, 0, 0, 0.18, 0, 0, 0, 0.02]
        return [b if m else 0.0 for b, m in zip(base, mask)]

    def _model_probs(self, obs, mask):
        import torch
        st = obs.state
        bb = float(st.get("bb", 2)) or 1.0
        stack, pot, to_call = float(st.get("stack", obs.bankroll)), float(st.get("pot", 0)), float(st.get("to_call", 0))
        others = [float(x) for x in st.get("stacks", [])] or [stack]
        n = int(st.get("n_players", 6))
        board = st.get("board", [])
        street = int(st.get("street", {0: 0, 3: 1, 4: 2, 5: 3}.get(len(board), 0)))
        acts = st.get("actions", [])
        raises = int(st.get("raises_this_street", sum(1 for a in acts if a.get("street", street) == street
                                                      and self._cls(a) in RAISES)))
        floats = [math.log1p(stack / bb) / 5, math.log1p(min(stack, max(others)) / bb) / 5, math.log1p(pot / bb) / 5,
                  math.log1p(to_call / bb) / 5, to_call / max(pot + to_call, 1e-9), raises / 4,
                  int(st.get("n_active", n)) / n, n / 10, math.log10(float(st.get("bb_usd", 1.0)))] \
            + self._tilt(obs.history, bb)
        board_ids = [card(c) for c in board[:5]] + [NO_CARD] * (5 - len(board[:5]))
        ints = [self._pos(st.get("position", 2), n), n, street, NO_CARD, NO_CARD, 0] + board_ids
        hist = [[0, 0, 0, 0]] * HIST_LEN
        toks = [[self._pos(a.get("position", 2), n) + 1, self._cls(a) + 1, int(a.get("street", 0)), int(bool(a.get("is_self")))]
                for a in acts][-HIST_LEN:]
        hist = hist[:HIST_LEN - len(toks)] + toks
        with torch.no_grad():
            logits = self.model(torch.tensor([floats]), torch.tensor([ints]), torch.tensor([hist]), torch.tensor([mask]))
        return logits.softmax(1)[0].tolist()

    @staticmethod
    def _pos(p, n):
        return POS_NAMES.get(p, 2) if isinstance(p, str) else max(0, min(9, int(p)))

    @staticmethod
    def _cls(a):
        kind = a.get("action", "call")
        return ACTIONS.index(kind) if kind in ACTIONS else {"raise": 5, "bet": 5}.get(kind, 2)

    @staticmethod
    def _tilt(history, bb):
        """Same 8 tilt features as preprocess.tilt_features, from this session's earlier hands."""
        if not history:
            return [0.0] * 7 + [1.0]
        nets = [float(h.get("net", 0)) / bb for h in history]
        since = next((i for i, x in enumerate(reversed(nets)) if x <= -BIG_LOSS_BB), None)
        return [slog(nets[-1]), slog(sum(nets[-5:])), slog(sum(nets)), math.log1p(len(nets)) / 5, math.log1p(1) / 3,
                1 / (1 + since) if since is not None else 0.0,
                sum(bool(h.get("vpip")) for h in history) / len(history), 0.0]

    def _to_action(self, c, st, legal, to_call, p):
        thought = f"{ACTIONS[c]} ({p:.0%})"
        if c == 0:
            return Action("fold", 0, thought)
        if c in (1, 2):
            return Action("check" if to_call <= 0 else "call", 0, thought)
        lo, hi = float(legal.get("min_raise", 0)), float(legal.get("max_raise", st.get("stack", 0)))
        if c == 9:
            amount = hi
        else:
            pot, now = float(st.get("pot", 0)), float(st.get("my_bet", 0)) + to_call
            amount = now + RAISE_FRACS[c - 3] * (pot + to_call)
        return Action("raise", round(max(lo, min(hi, amount)), 2), thought)
