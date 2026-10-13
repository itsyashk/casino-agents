"""The casino's rules of flow, shared by the window and headless modes.

Patrons arrive, pick a game with a free seat, play rounds by asking their brain, and leave when the brain
quits, they go broke, or the session hits MAX_SESSION. After leaving they stay away for a gap sampled from the
Banerjee return-time model (agents/return_time.py: hours, conditioned on the session's net outcome), then return
(re-buying to START_BANKROLL if broke). Time is in "steps": one round per seated patron per step.

Time scale: away steps = round(STEPS_PER_LOG2_HOUR * log2(1 + hours)), at least 1. Human gaps span 0.5 h to
2+ years, so a linear scale would empty the floor; the log scale keeps the order (shorter gap -> sooner back):
0.5 h = 4 steps, 1 day = 28, 1 week = 44, 1 month = 57. The window plays one step as director.STEP_SECONDS.
Logs keep the sampled hours, so gap comparisons with the human data are in real hours.
"""
import logging
import math
import random

from agents.brain import Observation

from .brains import load_brains
from .games import house_games
from .games import poker
from .patron import START_BANKROLL, Patron

log = logging.getLogger("simulation")

MAX_SESSION = 200          # safety cap on rounds per session (logged as "cap", not as a quit)
GAP_STEPS = (5, 40)        # fallback away time (uniform steps) when the return-time model can't load
STEPS_PER_LOG2_HOUR = 6    # away steps per doubling of (1 + hours); see the module docstring
POKER_WAIT = 10            # steps a lone poker player waits for an opponent before leaving


def load_return_time():
    try:
        from agents.return_time import ReturnTime
        rt = ReturnTime()
        if rt.ok:
            return rt
        log.warning("no Banerjee session data or checkpoints/return_time.json: uniform gaps %s", GAP_STEPS)
    except Exception as e:
        log.warning("return-time model failed to load (%s): uniform gaps %s", e, GAP_STEPS)
    return None


class Casino:
    def __init__(self, seed=0, on_event=None):
        self.rng = random.Random(seed)
        self.on_event = on_event or (lambda e: None)
        self.games = house_games()
        self.return_time = load_return_time()
        self.gaps = []                                # (game, session net, away hours) per departure
        self.registry_ok, brains = load_brains(seed)
        self.patrons = [Patron(*b) for b in brains]
        for i, p in enumerate(self.patrons):
            p.away = i                                # stagger the first arrivals
        self.step_no = 0
        self.hands = 0
        self.poker_wait = {}

    def emit(self, **e):
        e["step"] = self.step_no
        self.on_event(e)
        return e

    def capacity(self, game):
        return poker.SEATS if game == "poker" else self.games[game].seats

    def seated(self, game):
        return [p for p in self.patrons if p.game == game]

    def arrive(self, p):
        """Pick a game with a free seat at random and sit down. Returns the game name."""
        open_games = [g for g in ("slots", "roulette", "blackjack", "poker")
                      if len(self.seated(g)) < self.capacity(g)]
        game = self.rng.choice(open_games)
        taken = {q.seat for q in self.seated(game)}
        p.game, p.seat = game, min(set(range(self.capacity(game))) - taken)
        if p.bankroll < 2:
            p.bankroll = float(START_BANKROLL)
            p.stats["rebuys"] += 1
        p.session = []
        p.stats["sessions"] += 1
        p.brain.reset(game, p.bankroll)
        self.poker_wait[p.key] = 0
        self.emit(type="enter", agent=p.key, game=game, seat=p.seat, bankroll=p.bankroll)
        return game

    def leave(self, p, reason):
        key = {"quit": "quits", "broke": "busts", "cap": "caps"}.get(reason)
        if key:
            p.stats[key] += 1
        net, stake = sum(r["net"] for r in p.session), sum(r["bet"] for r in p.session)
        gap = {}
        if self.return_time:
            hours, gap_bin = self.return_time.sample(p.game, net, stake, self.rng)
            p.away = max(1, round(STEPS_PER_LOG2_HOUR * math.log2(1 + hours)))
            gap = {"away_hr": round(hours, 2), "gap_bin": gap_bin}
            self.gaps.append((p.game, net, hours))
        else:
            p.away = self.rng.randint(*GAP_STEPS)
        self.emit(type="leave", agent=p.key, game=p.game, reason=reason, bankroll=p.bankroll,
                  rounds=len(p.session), session_net=net, away_steps=p.away, **gap)
        p.game, p.seat = None, None

    def end_reason(self, p, quit=False):
        min_bet = 2 if p.game == "poker" else 1
        if quit:
            return "quit"
        if p.bankroll < min_bet:
            return "broke"
        if len(p.session) >= MAX_SESSION:
            return "cap"
        return None

    def house_round(self, p):
        """One round of slots/roulette/blackjack for p. Returns the round event (with "leave": reason or None)."""
        g = self.games[p.game]
        obs = Observation(game=p.game, bankroll=p.bankroll, history=list(p.session),
                          legal=g.legal(p.bankroll), state=g.state())
        act = p.decide(obs)
        if act.kind == "quit":
            p.decisions.append({"game": p.game, "kind": "quit", "bet": 0, "outcome": "", "net": 0,
                                "thought": act.thought})
            return self.emit(type="round", agent=p.key, game=p.game, kind="quit", bet=0, net=0,
                             outcome="", bankroll=p.bankroll, thought=act.thought, leave="quit")
        lo, hi = obs.legal["min_bet"], obs.legal["max_bet"]
        bet = min(max(act.amount or lo, lo), hi)
        if p.game == "slots":
            bet = int(bet)
        res = g.play(bet, self.rng)
        p.record(p.game, bet, res["outcome"], res["net"], "bet", act.thought)
        extra = {k: v for k, v in res.items() if k not in ("outcome", "net")}
        return self.emit(type="round", agent=p.key, game=p.game, kind="bet", bet=bet, net=res["net"],
                         outcome=res["outcome"], bankroll=p.bankroll, thought=act.thought,
                         leave=self.end_reason(p), **extra)

    def poker_hand(self):
        """Play one hand with everyone at the poker table. Returns (action events, result events)."""
        seated = sorted(self.seated("poker"), key=lambda p: p.seat)
        k = self.hands % len(seated)                  # rotate the button
        players = seated[k:] + seated[:k]
        self.hands += 1
        actions, results = poker.play_hand(players, lambda p, obs: p.decide(obs))
        acts = [self.emit(type="poker_action", game="poker", hand=self.hands, **a) for a in actions]
        outs = []
        for p, r in zip(players, results):
            p.record("poker", r["bet"], r["outcome"], r["net"], "hand", "", vpip=r["vpip"])
            outs.append(self.emit(type="round", agent=p.key, game="poker", kind="hand", hand=self.hands,
                                  bet=r["bet"], net=r["net"], outcome=r["outcome"], bankroll=p.bankroll,
                                  thought="", hole=r["hole"], vpip=r["vpip"], leave=self.end_reason(p, r["quit"])))
        return acts, outs

    def step(self):
        """Advance one step (headless mode): arrivals, one round per seated patron, departures."""
        self.step_no += 1
        for p in self.patrons:
            if p.game is None:
                p.away -= 1
                if p.away <= 0:
                    self.arrive(p)
        for p in self.patrons:
            if p.game in self.games:
                ev = self.house_round(p)
                if ev["leave"]:
                    self.leave(p, ev["leave"])
        table = self.seated("poker")
        if len(table) >= 2:
            for ev in self.poker_hand()[1]:
                if ev["leave"]:
                    self.leave(next(p for p in self.patrons if p.key == ev["agent"]), ev["leave"])
        for p in table if len(table) == 1 else []:
            self.poker_wait[p.key] += 1
            if self.poker_wait[p.key] >= POKER_WAIT:
                self.leave(p, "no_opponent")

    def summary(self):
        out = {}
        for p in self.patrons:
            s = dict(p.stats)
            s["mean_bet"] = s["wagered"] / s["rounds"] if s["rounds"] else 0
            out[p.key] = {"name": p.name, "design": p.design, "trained": p.trained, "bankroll": p.bankroll, **s}
        return {"steps": self.step_no, "poker_hands": self.hands, "registry_ok": self.registry_ok,
                "agents": out, "return_gaps": self.gap_summary()}

    def gap_summary(self):
        """Per game: mean/median away hours after winning vs losing sessions, sim vs human training data."""
        if not self.return_time:
            return {}
        out = {}
        for game in sorted({g for g, _, _ in self.gaps}):
            win = sorted(h for g, n, h in self.gaps if g == game and n > 0)
            loss = sorted(h for g, n, h in self.gaps if g == game and n < 0)
            mean = lambda v: sum(v) / len(v) if v else None
            med = lambda v: v[len(v) // 2] if v else None
            human = self.return_time.model.get(game, {}).get("human")   # poker: pooled house games, no human row
            out[game] = {"sim": {"mean_win": mean(win), "mean_loss": mean(loss), "median_win": med(win),
                                 "median_loss": med(loss), "n_win": len(win), "n_loss": len(loss)},
                         "human": human}
        return out
